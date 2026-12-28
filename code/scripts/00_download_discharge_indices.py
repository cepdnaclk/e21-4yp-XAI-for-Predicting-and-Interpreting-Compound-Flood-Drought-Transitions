"""
Download the small extras that are not on Earth Engine:
  - river discharge near the two dry-zone gauges: GloFAS v4 reanalysis,
    up to mid-2022, through the free Open-Meteo flood API (no account)
  - ONI (El Nino) and DMI (Indian Ocean Dipole) monthly indices from NOAA

Output: data/raw/interim/glofas/glofas_v4_<station>.nc
        data/raw/interim/indices/oni.txt, dmi.txt

Run:  pip install requests xarray netcdf4 pandas numpy
      python scripts/00_download_discharge_indices.py

IMPORTANT: GloFAS is a MODEL, not a measurement. For each station this looks at
the 3x3 block of 5 km cells around it and keeps the one with the largest flow
(the main river). STATIONS holds approximate town positions: replace them with
the Irrigation Department's gauge coordinates, and check the chosen cell.
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import xarray as xr

RAW = Path(__file__).resolve().parents[1] / "data/raw/interim"
API = "https://flood-api.open-meteo.com/v1/flood"
STATIONS = {                       # approximate lat, lon - CONFIRM
    "manampitiya": (7.91, 81.09),
    "elahera": (7.72, 80.79),
}
PERIODS = [("1984-01-01", "1993-12-31"), ("1994-01-01", "2003-12-31"),
           ("2004-01-01", "2013-12-31"), ("2014-01-01", "2022-06-30")]
INDICES = {
    "oni.txt": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
    "dmi.txt": "https://psl.noaa.gov/gcos_wgsp/Timeseries/Data/dmi.had.long.data",
}


def get(url, **params):
    for attempt in range(1, 6):
        try:
            r = requests.get(url, params=params, timeout=120)
            if r.status_code == 429:           # over the free per-minute limit
                raise RuntimeError("rate limited: " + r.text[:120])
            r.raise_for_status()
            return r
        except Exception as e:
            err = e
            if attempt < 5:
                time.sleep(65 if "rate limited" in str(e) else 10 * attempt)
    raise RuntimeError(err)


def series(lat, lon, start, end):
    j = get(API, latitude=round(lat, 3), longitude=round(lon, 3),
            daily="river_discharge", cell_selection="nearest",
            start_date=start, end_date=end).json()
    s = pd.Series(j["daily"]["river_discharge"], dtype="float64",
                  index=pd.to_datetime(j["daily"]["time"]))
    return s, j["latitude"], j["longitude"]


def station(name, lat, lon):
    out = RAW / "glofas" / f"glofas_v4_{name}.nc"
    if out.exists():
        print(f"{name}: already done")
        return
    best = None
    for dy in (-0.05, 0, 0.05):
        for dx in (-0.05, 0, 0.05):
            s, _, _ = series(lat + dy, lon + dx, "2010-01-01", "2010-12-31")
            m = s.mean()
            print(f"  {name} cell {lat + dy:.2f}N {lon + dx:.2f}E: mean {m:.1f} m3/s")
            if np.isfinite(m) and (best is None or m > best[0]):
                best = (m, lat + dy, lon + dx)
    if best is None:
        raise RuntimeError("no discharge data in any nearby cell")
    parts = []
    for a, b in PERIODS:
        s, la, lo = series(best[1], best[2], a, b)
        parts.append(s)
        time.sleep(20)                         # stay under the free limits
    s = pd.concat(parts)
    # The service has no data for some early years. Report which years are
    # empty, then keep everything from the first to the last valid day.
    empty = s.isna().groupby(s.index.year).mean()
    for y, share in empty[empty > 0].items():
        print(f"  {name} {y}: {share:.0%} of days empty")
    if s.notna().sum() < 3650:
        raise RuntimeError("less than 10 years of data, not saving")
    s = s.loc[s.first_valid_index():s.last_valid_index()]
    s.index.name = "time"
    ds = xr.Dataset({"discharge": ("time", s.values, {"units": "m3/s"})},
                    coords={"time": s.index},
                    attrs={"source": "GloFAS v4 reanalysis via Open-Meteo flood API",
                           "station": name, "lat": la, "lon": lo,
                           "note": "modelled, not observed"})
    tmp = out.with_suffix(".part")
    ds.to_netcdf(tmp)
    tmp.rename(out)
    print(f"{name}: saved {s.index[0].date()} to {s.index[-1].date()}, "
          f"{s.isna().sum()} empty days inside, cell {la:.3f}N {lo:.3f}E, mean {s.mean():.1f} m3/s")


def main():
    (RAW / "glofas").mkdir(parents=True, exist_ok=True)
    (RAW / "indices").mkdir(parents=True, exist_ok=True)
    failed = []
    for fn, url in INDICES.items():
        try:
            text = get(url).text
            if "1990" not in text or "<html" in text.lower():
                raise RuntimeError("did not get a data table")
            (RAW / "indices" / fn).write_text(text)
            print(f"saved {fn}")
        except Exception as e:
            failed.append(f"{fn}: {e}")
    for name, (lat, lon) in STATIONS.items():
        try:
            station(name, lat, lon)
        except Exception as e:
            failed.append(f"{name}: {e}")
    print("\nFAILED:\n  " + "\n  ".join(failed) if failed else "\nAll done.")


if __name__ == "__main__":
    main()
