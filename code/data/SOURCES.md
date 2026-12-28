# Data sources log

| Dataset | Provider | Variables | Stations / area | Period | Date received | Terms of use |
|---|---|---|---|---|---|---|
| CHIRPS v3.0 daily (rnl) | UCSB Climate Hazards Center; 1981 from the CHC server, the rest via Google Earth Engine | Rainfall (mm/day) | 79.5-81.6 E, 6.6-9.2 N, 0.05° grid | 1981-2025 | 2026-12-17 (1981), 2026-12-28 (rest) | Public domain; cite doi:10.15780/G2JQ0P |
| ERA5-Land daily aggregates | ECMWF / Copernicus, via Google Earth Engine | Temperature (mean, min, max), dewpoint, 10 m wind (u, v), soil water layers 1-3, solar radiation, potential evaporation (do not use: values far too high) | 79.5-81.6 E, 6.6-9.2 N, 0.1° grid | 1981-2025 | 2026-12-17 (1990-2024), 2026-12-28 (rest) | Copernicus licence, attribution required (to confirm) |
| GloFAS v4 reanalysis | Copernicus Emergency Management Service, via Open-Meteo Flood API | River discharge (m3/s), modelled, not measured | Cells near Manampitiya (7.975 N, 81.075 E) and Elahera (7.775 N, 80.825 E) | 1997-01-01 to 2022-06-30 | 2026-12-28 | Free for non-commercial use, attribution required (to confirm). Testing only: peaks jump after 2010 |
| ONI | NOAA Climate Prediction Center | El Nino index (3-month means) | Nino 3.4 region | 1950-2026 | 2026-12-28 | Public, cite NOAA CPC (to confirm) |
| DMI (HadISST1.1) | NOAA Physical Sciences Laboratory | Indian Ocean Dipole index (monthly) | Tropical Indian Ocean | 1870 to May 2026 | 2026-12-28 | Public, cite NOAA PSL (to confirm) |