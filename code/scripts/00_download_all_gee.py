"""
Download everything still missing that Google Earth Engine can provide:
CHIRPS v3 rainfall and the ERA5-Land variables, 1981-2025, one file per
variable per year. Files already on disk are skipped, so you can stop
(Ctrl+C) and rerun at any time.

It uses the same project, grid and file names as the earlier scripts:
  data/raw/interim/chirps/chirps_v3_rnl_daily_<year>.nc
  data/raw/interim/era5_land_gee/era5land_<variable>_<year>.nc

Setup (already done if 00_download_era5_land_gee.py worked for you):
    pip install earthengine-api rasterio xarray netcdf4 numpy pandas
    earthengine authenticate

Run (from any folder):
    python scripts/00_download_all_gee.py

Notes:
- Days are UTC days. Temperatures in K, soil water in m3/m3, wind in m/s,
  rainfall in mm/day.
- ssrd_sum (solar radiation, J/m2/day) stands in for sunshine hours.
- pet_sum is ERA5-Land potential evaporation in metres/day and is NEGATIVE
  (ECMWF counts upward fluxes as negative). It assumes well-watered cropland
  and can be too high in dry conditions.
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import numpy as np
import pandas as pd
import xarray as xr
from rasterio.io import MemoryFile

# ---- settings ---------------------------------------------------------------
PROJECT = "fyp-g9-ee"
START_YEAR, END_YEAR = 1981, 2025
WORKERS = 3
TRIES = 4
RAW = Path(__file__).resolve().parents[1] / "data/raw/interim"

# lon0/lat0 = CENTRE of the top-left pixel
CHIRPS = dict(col="UCSB-CHC/CHIRPS/V3/DAILY_RNL", res=0.05,
              lon0=79.525, lat0=9.175, nx=42, ny=52)
ERA5 = dict(col="ECMWF/ERA5_LAND/DAILY_AGGR", res=0.1,
            lon0=79.5, lat0=9.2, nx=22, ny=27)

ERA5_BANDS = {
    "temperature_2m": "t2m_mean",
    "temperature_2m_min": "t2m_min",
    "temperature_2m_max": "t2m_max",
    "dewpoint_temperature_2m": "d2m_mean",
    "u_component_of_wind_10m": "u10_mean",
    "v_component_of_wind_10m": "v10_mean",
    "volumetric_soil_water_layer_1": "swvl1",
    "volumetric_soil_water_layer_2": "swvl2",
    "volumetric_soil_water_layer_3": "swvl3",
    "surface_solar_radiation_downwards_sum": "ssrd_sum",
    "potential_evaporation_sum": "pet_sum",
}
# -----------------------------------------------------------------------------


def jobs():
    """Yield (product, band, variable name, units, year, output path)."""
    for y in range(START_YEAR, END_YEAR + 1):
        yield (CHIRPS, "precipitation", "precip", "mm/day", y,
               RAW / "chirps" / f"chirps_v3_rnl_daily_{y}.nc")
    for y in range(START_YEAR, END_YEAR + 1):
        for band, short in ERA5_BANDS.items():
            yield (ERA5, band, short, None, y,
                   RAW / "era5_land_gee" / f"era5land_{short}_{y}.nc")


def coords(p, folder):
    """Pixel centres. Reuse the values in an existing file of the same product,
    because tiny rounding differences would stop xarray lining files up."""
    lats = p["lat0"] - p["res"] * np.arange(p["ny"])
    lons = p["lon0"] + p["res"] * np.arange(p["nx"])
    for f in sorted(folder.glob("*.nc")):
        with xr.open_dataset(f) as d:
            la, lo = d.lat.values, d.lon.values
        if (la.shape == lats.shape and lo.shape == lons.shape
                and np.allclose(la, lats, atol=1e-3)
                and np.allclose(lo, lons, atol=1e-3)):
            return la, lo
    return lats, lons


def fetch(p, band, year):
    col = (ee.ImageCollection(p["col"])
           .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
           .select(band))
    times = col.aggregate_array("system:time_start").getInfo()
    tif = ee.data.computePixels({
        "expression": col.toBands().unmask(-9999).toFloat(),
        "fileFormat": "GEO_TIFF",
        "grid": {
            "dimensions": {"width": p["nx"], "height": p["ny"]},
            "affineTransform": {
                "scaleX": p["res"], "shearX": 0,
                "translateX": p["lon0"] - p["res"] / 2,
                "shearY": 0, "scaleY": -p["res"],
                "translateY": p["lat0"] + p["res"] / 2,
            },
            "crsCode": "EPSG:4326",
        },
    })
    with MemoryFile(tif) as mem, mem.open() as src:
        data = src.read().astype("float32")
    data[data <= -9998] = np.nan
    if data.shape[0] != len(times):
        raise RuntimeError(f"got {data.shape[0]} bands for {len(times)} days")
    dates = pd.to_datetime(times, unit="ms").normalize()
    order = np.argsort(dates)
    dates, data = dates[order], data[order]
    full = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    if not dates.equals(full):
        raise RuntimeError(f"year is incomplete: {len(dates)} of {len(full)} days")
    if np.isnan(data).all(axis=(1, 2)).any():
        raise RuntimeError("at least one day is completely empty")
    return dates, data


def run(job, latlon):
    p, band, short, units, year, out = job
    for attempt in range(1, TRIES + 1):
        try:
            dates, data = fetch(p, band, year)
            break
        except Exception as e:
            err = e
            if attempt < TRIES:
                time.sleep(10 * attempt)
    else:
        return f"{short} {year}: {err}"
    lats, lons = latlon
    ds = xr.Dataset(
        {short: (("time", "lat", "lon"), data, {"units": units} if units else {})},
        coords={"time": dates, "lat": lats, "lon": lons},
        attrs={"source": f"{p['col']} via Google Earth Engine", "ee_band": band},
    )
    tmp = out.with_suffix(".nc.part")
    ds.to_netcdf(tmp)
    tmp.rename(out)
    return None


def main():
    todo = [j for j in jobs() if not j[5].exists()]
    print(f"{len(todo)} files to download")
    if not todo:
        return
    ee.Initialize(project=PROJECT)
    grids = {}
    for p, name in ((CHIRPS, "chirps"), (ERA5, "era5_land_gee")):
        (RAW / name).mkdir(parents=True, exist_ok=True)
        grids[p["col"]] = coords(p, RAW / name)
    failed = []
    with ThreadPoolExecutor(WORKERS) as pool:
        futs = {pool.submit(run, j, grids[j[0]["col"]]): j for j in todo}
        for i, f in enumerate(as_completed(futs), 1):
            name, err = futs[f][5].name, f.result()
            print(f"[{i}/{len(todo)}] " + (f"FAILED {err}" if err else f"saved {name}"),
                  flush=True)
            if err:
                failed.append(err)
    print(f"\n{len(failed)} failed. Run again to retry them." if failed else "\nAll done.")


if __name__ == "__main__":
    main()
