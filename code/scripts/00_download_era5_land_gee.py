"""
Download ERA5-Land DAILY data for a box around the Mahaweli basin from
Google Earth Engine (much faster than the Copernicus CDS queue).

Dataset: ECMWF/ERA5_LAND/DAILY_AGGR  (daily aggregates of hourly ERA5-Land)
One request per variable per year; the box is tiny, so each is quick.

One-time setup:
  1. Sign up for Earth Engine (free for students / non-commercial):
     https://earthengine.google.com  -> "Get started"
     This makes a Google Cloud project; note its PROJECT ID (e.g. "fyp-g9-ee").
  2. pip install earthengine-api rasterio xarray netcdf4 numpy pandas
  3. In a terminal, once:   earthengine authenticate
  4. Put your project ID in PROJECT below.

Run (from any folder):
    python scripts/00_download_era5_land_gee.py

Output: data/raw/interim/era5_land_gee/era5land_<variable>_<year>.nc
Years/variables already saved are skipped, so you can stop and rerun.

Notes:
- Days here are UTC days (not Sri Lankan days as in the CDS version).
- Temperatures are in kelvin; soil water is m3/m3; wind in m/s.
"""
import time
from pathlib import Path

import ee
import numpy as np
import pandas as pd
import xarray as xr
from rasterio.io import MemoryFile

# ---- settings ---------------------------------------------------------------
PROJECT = "fyp-g9-ee"   # your Earth Engine project ID
START_YEAR, END_YEAR = 1990, 2024
# Saved under code/ wherever you run the script from
CODE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = CODE_DIR / "data/raw/interim/era5_land_gee"

# Earth Engine band name -> short name used in our files
VARIABLES = {
    "temperature_2m": "t2m_mean",
    "temperature_2m_min": "t2m_min",
    "temperature_2m_max": "t2m_max",
    "dewpoint_temperature_2m": "d2m_mean",
    "u_component_of_wind_10m": "u10_mean",
    "v_component_of_wind_10m": "v10_mean",
    "volumetric_soil_water_layer_1": "swvl1",   # 0-7 cm
    "volumetric_soil_water_layer_2": "swvl2",   # 7-28 cm
    "volumetric_soil_water_layer_3": "swvl3",   # 28-100 cm
}

# Grid: ERA5-Land's own 0.1 degree points from 79.5-81.6 E and 6.6-9.2 N.
# (Pixel edges sit 0.05 degree outside the points, so nothing is resampled.)
RES = 0.1
WEST, NORTH = 79.5, 9.2
WIDTH, HEIGHT = 22, 27          # 79.5..81.6 and 9.2..6.6, inclusive
TRIES = 4
# -----------------------------------------------------------------------------

GRID = {
    "dimensions": {"width": WIDTH, "height": HEIGHT},
    "affineTransform": {
        "scaleX": RES, "shearX": 0, "translateX": WEST - RES / 2,
        "shearY": 0, "scaleY": -RES, "translateY": NORTH + RES / 2,
    },
    "crsCode": "EPSG:4326",
}
LONS = WEST + RES * np.arange(WIDTH)
LATS = NORTH - RES * np.arange(HEIGHT)


def get_year(band, year):
    """Return (dates, array[time, lat, lon]) for one variable and one year."""
    col = (ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
           .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
           .select(band))
    # Day names ("YYYYMMDD"), in the same order as the bands of toBands()
    ids = col.aggregate_array("system:index").getInfo()
    # One band per day. Sea pixels have no data; mark them -9999 (otherwise
    # Earth Engine sends them as 0, which looks like 0 K / 0 soil moisture).
    stacked = col.toBands().unmask(-9999)
    # Ask for a GeoTIFF: the NUMPY format breaks with 365+ bands on new NumPy
    tif = ee.data.computePixels({
        "expression": stacked,
        "fileFormat": "GEO_TIFF",
        "grid": GRID,
    })
    with MemoryFile(tif) as mem, mem.open() as src:
        data = src.read().astype("float32")          # (time, lat, lon)
    data[data <= -9999] = np.nan                     # sea -> NaN
    if data.shape[0] != len(ids):
        raise RuntimeError(f"got {data.shape[0]} bands but {len(ids)} days")
    dates = pd.to_datetime(ids, format="%Y%m%d")
    order = np.argsort(dates)
    return dates[order], data[order]


def main():
    ee.Initialize(project=PROJECT)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    for year in range(START_YEAR, END_YEAR + 1):
        for band, short in VARIABLES.items():
            out = OUT_DIR / f"era5land_{short}_{year}.nc"
            if out.exists():
                continue
            for attempt in range(1, TRIES + 1):
                try:
                    dates, data = get_year(band, year)
                    break
                except Exception as e:
                    err = e
                    time.sleep(10 * attempt)
            else:
                failed.append(f"{short} {year}: {err}")
                print(f"FAILED {short} {year}: {err}")
                continue
            ds = xr.Dataset(
                {short: (("time", "lat", "lon"), data)},
                coords={"time": dates, "lat": LATS, "lon": LONS},
                attrs={"source": "ECMWF/ERA5_LAND/DAILY_AGGR via Google Earth Engine",
                       "ee_band": band},
            )
            tmp = out.with_suffix(".nc.part")
            ds.to_netcdf(tmp)
            tmp.rename(out)
            print(f"saved {out.name} ({len(dates)} days)")
    if failed:
        print(f"\n{len(failed)} file(s) failed. Run the script again to retry them.")
    else:
        print("\nAll done.")


if __name__ == "__main__":
    main()
