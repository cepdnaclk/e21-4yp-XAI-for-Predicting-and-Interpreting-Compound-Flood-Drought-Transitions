"""
Download ERA5-Land daily statistics (temperature, soil moisture, and the
humidity/wind inputs) for a box around the Mahaweli basin, from the
Copernicus Climate Data Store (CDS).

The CDS only accepts about ONE MONTH per request, and rejects jobs if you
queue several at once, so this asks for one month at a time, one after another.

One-time setup:
  1. Make a free account at https://cds.climate.copernicus.eu
  2. Open the dataset page "ERA5-Land post-processed daily statistics"
     (derived-era5-land-daily-statistics), Download tab, accept the licence.
  3. Put your API key in ~/.cdsapirc (your home folder, NOT the repo):
         url: https://cds.climate.copernicus.eu/api
         key: <your-key>
  4. pip install cdsapi

Run (from any folder):
    python scripts/00_download_era5_land.py

Each request waits in the CDS queue, so the full run can take a long time.
Months already downloaded are skipped, so you can stop (Ctrl+C) and rerun.

Output: data/raw/interim/era5_land/<statistic>/<year>/<year>-<month>/*.nc
(the CDS sends one NetCDF per variable, inside a zip; this unzips it)
"""
import shutil
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cdsapi

# ---- settings ---------------------------------------------------------------
# CDS wants the box as [north, west, south, east]
AREA = [9.2, 79.5, 6.6, 81.6]
START_YEAR, END_YEAR = 1981, 2025
# Saved under code/ wherever you run the script from
CODE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = CODE_DIR / "data/raw/interim/era5_land"
PARALLEL = 1      # the CDS rejects jobs if you queue several at once: keep at 1
TRIES = 5         # attempts per month before moving on

# daily mean of everything; min and max of temperature only
REQUESTS = {
    "daily_mean": [
        "2m_temperature",
        "2m_dewpoint_temperature",        # -> relative humidity later
        "10m_u_component_of_wind",        # -> wind speed later
        "10m_v_component_of_wind",
        "volumetric_soil_water_layer_1",  # 0-7 cm
        "volumetric_soil_water_layer_2",  # 7-28 cm
        "volumetric_soil_water_layer_3",  # 28-100 cm
    ],
    "daily_minimum": ["2m_temperature"],
    "daily_maximum": ["2m_temperature"],
}
# -----------------------------------------------------------------------------


def get_month(stat, year, month):
    """Download one statistic for one month. Returns an error message or None."""
    folder = OUT_DIR / stat / str(year) / f"{year}-{month:02d}"
    if folder.exists() and any(folder.glob("*.nc")):
        return None  # already done
    request = {
        "variable": REQUESTS[stat],
        "year": str(year),
        "month": f"{month:02d}",
        "day": [f"{d:02d}" for d in range(1, 32)],
        "daily_statistic": stat,
        "time_zone": "utc+05:30",   # Sri Lankan days, not UTC days
        "frequency": "1_hourly",
        "area": AREA,
    }
    tmp_dir = OUT_DIR / ".tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp = tmp_dir / f"{stat}_{year}_{month:02d}.download"
    last_err = None
    for attempt in range(1, TRIES + 1):
        try:
            client = cdsapi.Client(quiet=True)
            client.retrieve("derived-era5-land-daily-statistics", request).download(str(tmp))
            work = folder.with_name(folder.name + ".part")
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            if zipfile.is_zipfile(tmp):
                with zipfile.ZipFile(tmp) as z:
                    z.extractall(work)
            else:
                shutil.move(str(tmp), work / f"{stat}_{year}-{month:02d}.nc")
            tmp.unlink(missing_ok=True)
            work.rename(folder)  # only appears under its real name once complete
            return None
        except Exception as e:
            last_err = e
            msg = str(e)
            if "too large" in msg or "licence" in msg.lower():
                break  # retrying won't help
            if "queued requests" in msg:
                print(f"  CDS queue full, waiting 2 min before retrying {stat} {year}-{month:02d}")
                time.sleep(120)
            else:
                time.sleep(30 * attempt)
    return f"{stat} {year}-{month:02d}: {last_err}"


def main():
    jobs = [(s, y, m)
            for y in range(START_YEAR, END_YEAR + 1)
            for m in range(1, 13)
            for s in REQUESTS]
    print(f"{len(jobs)} monthly requests in total (done ones are skipped)")
    failed = []
    with ThreadPoolExecutor(max_workers=PARALLEL) as pool:
        futures = {pool.submit(get_month, *j): j for j in jobs}
        for i, f in enumerate(as_completed(futures), 1):
            s, y, m = futures[f]
            err = f.result()
            if err:
                failed.append(err)
                print(f"[{i}/{len(jobs)}] FAILED {err}")
            elif i % 10 == 0 or i == len(jobs):
                print(f"[{i}/{len(jobs)}] ... latest: {s} {y}-{m:02d}")
    if failed:
        print(f"\n{len(failed)} month(s) failed. Run the script again to retry them.")
    else:
        print("\nAll months downloaded.")


if __name__ == "__main__":
    main()
