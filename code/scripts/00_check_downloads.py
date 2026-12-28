"""
Check every downloaded file: is it there, does it open, does it hold the full
year, and are the values believable? Reads only; changes nothing.

Run:  python scripts/00_check_downloads.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

START_YEAR, END_YEAR = 1981, 2025
RAW = Path(__file__).resolve().parents[1] / "data/raw/interim"
# variable: (folder, file prefix, lowest and highest believable value)
CHECKS = {"precip": ("chirps", "chirps_v3_rnl_daily", 0, 1500)}
for v, lo, hi in [("t2m_mean", 275, 315), ("t2m_min", 270, 312), ("t2m_max", 278, 322),
                  ("d2m_mean", 265, 306), ("u10_mean", -30, 30), ("v10_mean", -30, 30),
                  ("swvl1", 0, 0.8), ("swvl2", 0, 0.8), ("swvl3", 0, 0.8),
                  ("ssrd_sum", 0, 3.5e7), ("pet_sum", -0.15, 0.005)]:
    CHECKS[v] = ("era5_land_gee", f"era5land_{v}", lo, hi)


def problem(path, var, year, lo, hi, grid):
    try:
        with xr.open_dataset(path) as d:
            a = d[var].load()
    except Exception as e:
        return f"cannot be read ({e})"
    full = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    if not pd.DatetimeIndex(a.time.values).equals(full):
        return f"wrong dates ({a.sizes['time']} of {len(full)} days)"
    if var == "ssrd_sum":
        # Earth Engine gives 0 instead of "no data" over the sea on some days.
        # Judge land cells only, using the temperature file as the land mask.
        t = path.with_name(f"era5land_t2m_mean_{year}.nc")
        if t.exists():
            with xr.open_dataset(t) as d:
                a = a.where(d["t2m_mean"].isel(time=0, drop=True).notnull().values)
    n = np.isnan(a.values)
    if n.all(axis=(1, 2)).any():
        return "has completely empty days"
    if (n.any(axis=0) != n.all(axis=0)).any():
        return "has gaps on some days"
    if float(a.min()) < lo or float(a.max()) > hi:
        return f"odd values ({float(a.min()):.3g} to {float(a.max()):.3g})"
    g = (a.lat.values, a.lon.values)
    if grid.setdefault(var, g) is not g and not all(
            np.array_equal(x, y) for x, y in zip(grid[var], g)):
        return "grid differs from the earlier years"
    return None


def main():
    years, grid, bad = range(START_YEAR, END_YEAR + 1), {}, []
    print(f"{'variable':10} {'good':>4} / {len(years)}   missing years")
    for var, (folder, prefix, lo, hi) in CHECKS.items():
        good, missing = 0, []
        for y in years:
            f = RAW / folder / f"{prefix}_{y}.nc"
            if not f.exists():
                missing.append(y)
                continue
            err = problem(f, var, y, lo, hi, grid)
            if err:
                bad.append(f"{f.name}: {err}")
            else:
                good += 1
        runs = []
        for y in missing:
            if runs and y == runs[-1][1] + 1:
                runs[-1][1] = y
            else:
                runs.append([y, y])
        txt = ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in runs) or "none"
        print(f"{var:10} {good:4} / {len(years)}   {txt}")
    for rel in ("glofas/glofas_v4_manampitiya.nc", "glofas/glofas_v4_elahera.nc",
                "indices/oni.txt", "indices/dmi.txt"):
        print(f"{rel:34} {'ok' if (RAW / rel).exists() else 'MISSING'}")
    print("\nNote: do not use pet_sum as evaporation. ERA5-Land's values are far too high "
          "here;\ncalculate it from temperature, dewpoint, wind and ssrd_sum instead.")
    print("\nPROBLEMS:\n  " + "\n  ".join(bad) if bad else "\nNo problems in the files present.")


if __name__ == "__main__":
    main()
