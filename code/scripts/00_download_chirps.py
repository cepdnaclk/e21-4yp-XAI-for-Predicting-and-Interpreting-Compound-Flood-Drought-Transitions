"""
Download CHIRPS v3 daily rainfall for a box around the Mahaweli basin.

Reads only the small window over Sri Lanka from each global daily GeoTIFF
(no full global download), and saves one NetCDF file per year.

- Retries each day several times (the CHIRPS server sometimes sends a broken
  piece of a file, which shows up as "not recognized as being in a supported
  file format" or "TIFFReadDirectory: Failed to read directory").
- Reads several days at once to save time.
- Only saves a year when every day of it was read. If some days still fail,
  that year is skipped and listed at the end: just run the script again.
- Years already saved are skipped, so you can stop (Ctrl+C) and rerun.

Run (from any folder):
    python scripts/00_download_chirps.py

Needs: pip install rasterio xarray netcdf4 numpy pandas
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# GDAL settings for reading files over HTTP. Must be set before importing rasterio.
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")  # don't list the server folder
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "5")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "60")

import numpy as np
import pandas as pd
import rasterio
import xarray as xr
from rasterio.windows import from_bounds

# ---- settings ---------------------------------------------------------------
# Box: [west, south, east, north] in degrees. Covers the whole Mahaweli basin
# with a margin, so a change of study area does not mean downloading again.
BBOX = (79.5, 6.6, 81.6, 9.2)
START_YEAR, END_YEAR = 1981, 2025
PRODUCT = "rnl"        # "rnl" (ERA5-based daily split) or "sat" (IMERG-based)
# Saved under code/ wherever you run the script from
CODE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = CODE_DIR / "data/raw/interim/chirps"
WORKERS = 4            # days read at the same time; keep it small, it's a shared server
TRIES = 5              # attempts per day before giving up on it for this run
URL = os.environ.get(
    "CHIRPS_URL",
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final/"
    "{p}/{y}/chirps-v3.0.{p}.{d}.tif",
)
# -----------------------------------------------------------------------------


def read_day(date):
    """Return (grid, lats, lons) for one day, or None if every try failed."""
    base = URL.format(p=PRODUCT, y=date.year, d=date.strftime("%Y.%m.%d"))
    last_err = None
    for attempt in range(1, TRIES + 1):
        # GDAL remembers a failed address and won't really retry it, so each
        # retry adds a harmless "?try=N" to make it a fresh address.
        url = base if attempt == 1 else f"{base}?try={attempt}"
        try:
            with rasterio.Env(VSI_CACHE=True):
                with rasterio.open(url) as src:
                    win = (from_bounds(*BBOX, transform=src.transform)
                           .round_offsets().round_lengths())
                    arr = src.read(1, window=win).astype("float32")
                    t = src.window_transform(win)
            arr[arr < 0] = np.nan  # nodata (-9999) -> NaN
            lons = t.c + t.a * (np.arange(arr.shape[1]) + 0.5)
            lats = t.f + t.e * (np.arange(arr.shape[0]) + 0.5)
            return arr, lats, lons
        except Exception as e:
            last_err = e
            time.sleep(2 * attempt)  # wait a bit longer after each failure
    print(f"  gave up on {date.date()} after {TRIES} tries: {last_err}")
    return None


def do_year(year, pool):
    out = OUT_DIR / f"chirps_v3_{PRODUCT}_daily_{year}.nc"
    if out.exists():
        print(f"{year}: already done, skipping")
        return True
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    t0 = time.time()

    # Days already read in an earlier, unfinished run of this year
    partial = OUT_DIR / f".partial_{PRODUCT}_{year}.npz"
    have = {}
    if partial.exists():
        with np.load(partial) as z:
            have = {k: z[k] for k in z.files}
    todo = [d for d in days if d.strftime("%Y%m%d") not in have]
    if have:
        print(f"{year}: resuming, {len(have) - 2} days already read, {len(todo)} to go")

    for d, r in zip(todo, pool.map(read_day, todo)):
        if r is not None:
            have[d.strftime("%Y%m%d")] = r[0]
            have["lat"], have["lon"] = r[1], r[2]

    failed = [d.date() for d in days if d.strftime("%Y%m%d") not in have]
    if failed:
        np.savez(partial, **have)  # keep what worked for the next run
        print(f"{year}: NOT saved yet, {len(failed)} day(s) failed "
              f"(first: {failed[0]}). Run the script again later.")
        return False
    lats, lons = have["lat"], have["lon"]
    data = np.stack([have[d.strftime("%Y%m%d")] for d in days])
    ds = xr.Dataset(
        {"precip": (("time", "lat", "lon"), data, {"units": "mm/day"})},
        coords={"time": days, "lat": lats, "lon": lons},
        attrs={"source": f"CHIRPS v3.0 daily {PRODUCT}", "bbox_wsen": str(BBOX)},
    )
    tmp = out.with_suffix(".nc.part")
    ds.to_netcdf(tmp)
    tmp.rename(out)  # only appears under its real name once complete
    partial.unlink(missing_ok=True)
    print(f"{year}: saved {out.name} ({time.time() - t0:.0f} s)")
    return True


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    not_done = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for year in range(START_YEAR, END_YEAR + 1):
            if not do_year(year, pool):
                not_done.append(year)
    if not_done:
        print(f"\nYears still missing: {not_done}. Run the script again to fill them.")
    else:
        print("\nAll years downloaded.")


if __name__ == "__main__":
    main()
