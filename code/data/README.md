# Data
Raw and processed data are NOT committed (file size and data-sharing terms). Only this README, SOURCES.md and .gitkeep files are tracked.

| Folder | Contents |
|---|---|
| raw/interim/ | data from other platforms, used until department data arrives |
| raw/department/meteorology/ | Dept. of Meteorology data, exactly as received |
| raw/department/irrigation/ | Dept. of Irrigation data, exactly as received |
| interim/ | cleaned, gap-filled, harmonised daily series |
| processed/ | merged station / zone-level tables |
| events/ | labelled flood, drought and transition events |
| features/ | model-ready tables (concurrent + antecedent features) |

Never edit files in raw/. Log every dataset in SOURCES.md.
