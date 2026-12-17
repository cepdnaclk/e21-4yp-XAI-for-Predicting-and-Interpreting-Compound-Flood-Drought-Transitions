---
layout: home
permalink: index.html

# Please update this with your repository name and title
repository-name: e21-4yp-XAI-for-Predicting-and-Interpreting-Compound-Flood-Drought-Transitions
title: Explainable AI for Predicting and Interpreting Compound Flood–Drought Transitions
---

[comment]: # "This is the standard layout for the project, but you can clean this and use your own template"

# Project Title

#### Team

- E/21/124, E.M.D.A. Ekanayake, [email](mailto:e21124@eng.pdn.ac.lk)
- E/21/193, B.V.N. Jayasinghe, [email](mailto:e21193@eng.pdn.ac.lk)
- E/21/325, W.B.R. Rashmika, [email](mailto:e21325@eng.pdn.ac.lk)

#### Supervisors

- U. Jayasinghe, [email](mailto:upuljm@eng.pdn.ac.lk)
- M.M.G.T. De Silva, [email](mailto:gouri@eng.pdn.ac.lk)

#### Table of content
 
1. [Abstract](#abstract)
2. [Related works](#related-works)
3. [Methodology](#methodology)
4. [Experiment Setup and Implementation](#experiment-setup-and-implementation)
5. [Results and Analysis](#results-and-analysis)
6. [Conclusion](#conclusion)
7. [Publications](#publications)
8. [Links](#links)
 
---
 
## Abstract
 
Floods and droughts are usually forecast as separate hazards, yet in many basins one follows the other: a dry spell ends in a sudden flood (drought-to-flood, DTF), or a flood season gives way to a rapid drought (flood-to-drought, FTD). These **compound flood–drought transitions** are harder to predict and more damaging than either hazard alone, because the state of the catchment before the event (how dry the soil is, how much water is stored) shapes what happens next.
 
This project builds an **explainable AI (XAI) framework** to predict and interpret these transitions in the **Mahaweli River Basin, Sri Lanka**, starting with the Dry Zone. We ask four questions:
 
- **RQ1: Prediction.** How well can Random Forest, XGBoost and LSTM models predict isolated floods, isolated droughts and DTF/FTD transitions, and does adding *antecedent* conditions (lagged soil moisture, prior streamflow) improve on concurrent weather alone?
- **RQ2: Drivers.** Using SHAP, PDP and ALE, which climatic and hydrological drivers and thresholds control transitions, and do they differ from those behind isolated events?
- **RQ3: Stability.** Are these driver rankings consistent across model types, cross-validation folds and time periods, measured with rank correlation?
- **RQ4: Decision support.** Can a prototype dashboard communicate the predicted event, its leading drivers and the model's confidence in a form water managers can use?
 
**Hypothesis:** antecedent-aware models will predict transitions more accurately and with more stable explanations than concurrent-only models, and antecedent soil moisture and preceding extremes will matter more for transitions than for isolated events.
 
## Related works
 
We carried out a systematic review following the **PRISMA 2020** statement, with search terms built using the **PICOS** framework. IEEE Xplore searches (2018–2026), supplementary searches and an OpenAlex verification search produced **222 records**, of which **42 studies** were included. They were analysed under four themes:
 
1. **Compound and sequential extremes:** drought–flood abrupt alternation (DFAA) and lagged compound events, mostly studied with statistical indices and copulas.
2. **Indices, labelling and data:** percentile thresholds, standardised indices (SPI, SRI, SDI) and reanalysis or satellite products (ERA5-Land, GLDAS, SMAP, ESA CCI).
3. **Machine learning in hydrology:** tree ensembles (RF, XGBoost) and sequence models (LSTM), whose cell states have been shown to track soil moisture and catchment memory.
4. **Explainability:** SHAP, PDP, ALE, LIME, integrated gradients and permutation importance, along with their assumptions and known limitations.
 
**Gaps identified:**
 
| RQ | Gap in the literature |
|----|-----------------------|
| RQ1 | No antecedent-vs-concurrent comparison for DTF/FTD prediction, and no study in a tropical two-monsoon setting |
| RQ2 | No ML–XAI comparison of the drivers of compound versus isolated events |
| RQ3 | No fold-level stability metric for driver rankings, and no uncertainty bounds on attributions |
| RQ4 | No user evaluation of an XAI dashboard or of communicated confidence for water managers |
 
The field is recent: 31 of the 42 studies were published in 2024–2026. Transition research and ML–XAI research have only begun to overlap, and no reviewed study combines transition prediction with a test of explanation stability. This project addresses that gap.
 
## Methodology
 
The work has two parts: an engineering pipeline and a comparative evaluation.
 
**1. Study area**
- The Mahaweli River Basin spans Sri Lanka's Wet (upper), Intermediate (middle) and Dry (lower) climatic zones and includes a regulated reservoir cascade.
- The basin boundary is clipped in **EPSG:4326** so gridded satellite and reanalysis data line up with local gauging stations.
 
**2. Hazard and event labelling**
- *Drought:* Standardized Precipitation Index (**SPI-1/3/6/12**) and Streamflow Drought Index (**SDI**). The primary extreme threshold is **−2.0**, with −1.5 and −1.0 tested as sensitivity cases.
- *Flood:* minor, major and critical water-level or discharge thresholds for each gauging station.
- *Target classes (monthly, 5 classes):* None, Isolated Flood, Isolated Drought, Drought-to-Flood (DTF), Flood-to-Drought (FTD).
 
**3. Modelling**
- **Concurrent-only** baselines (weather in the same month) are compared against **antecedent-aware** models that add lagged soil moisture, prior streamflow and storage.
- The model families are **Random Forest** and **XGBoost** (tree ensembles with exact TreeSHAP, whose rankings can be cross-checked against each other) and **LSTM** (which learns catchment memory implicitly from the input sequence).
 
**4. Validation**
- Data is split **chronologically** into train, validation and test sets, with a gap buffer between them and no random shuffling, so future data cannot leak into training.
- Because transition events are rare and the classes are imbalanced, we report **balanced accuracy**, **macro-F1** and **PR-AUC** rather than plain accuracy.
 
**5. Explainability and stability**
- **SHAP** gives global and per-prediction driver attributions.
- **PDP**, checked against **ALE**, is used because inputs such as rainfall and soil moisture are correlated. ALE also recovers non-linear tipping-point thresholds.
- Stability is measured with **rank correlation** of feature importance across folds, model families and time periods.
 
**6. Decision support**
- A prototype dashboard will show the predicted event type, its leading drivers, feature interactions and model confidence.
 
## Experiment Setup and Implementation
 
**Data sources**
 
| Type | Source |
|------|--------|
| Station rainfall and climate | Department of Meteorology, Sri Lanka |
| River discharge, stage and irrigation tanks | Department of Irrigation, Sri Lanka |
| Reservoir levels, inflow and releases | Mahaweli Authority of Sri Lanka / Ceylon Electricity Board |
| Gridded rainfall | CHIRPS |
| Reanalysis climate and soil | ERA5-Land |
| Simulated river discharge | GloFAS |
| Satellite soil moisture | ESA CCI, SMAP L4 |
| Evapotranspiration | GLEAM |
| Climate indices | NOAA ONI (ENSO), DMI (Indian Ocean Dipole) |
 
Requests for departmental station records have been submitted. Until those records arrive, development continues on the open global products listed above as proxies.
 
**Pipeline architecture**
- The daily data pipeline is driven by configuration: each data source is a single YAML/JSON entry.
- Proxy datasets can therefore be swapped for departmental station records without changing code.
- Daily data is aggregated to monthly features, lagged antecedent features are added, and events are labelled for modelling.
 
**Tech stack**
- Python: `pandas`, `xarray`, `geopandas`, `scikit-learn`, `xgboost`
- PyTorch / TensorFlow for the LSTM
- `shap` and ALE/PDP tooling for explainability
 
## Results and Analysis
 
*This section will be updated as experiments are completed. Planned results:*
 
- **Phase 1 – Baseline:** SPI-3 and SDI series, and counts of each event class per climatic zone
- **Ablation:** concurrent-only vs antecedent-aware performance for RF, XGBoost and LSTM
- **Drivers:** SHAP, PDP and ALE comparisons of compound vs isolated events, including threshold values
- **Stability:** rank-correlation metrics across folds, models and time periods
- **Dashboard:** prototype and feedback from users
 
## Conclusion
 
*To be completed after the experimental evaluation and comparative analysis.*

## Publications
[//]: # "Note: Uncomment each once you uploaded the files to the repository"

<!-- 1. [Semester 7 report](./) -->
<!-- 2. [Semester 7 slides](./) -->
<!-- 3. [Semester 8 report](./) -->
<!-- 4. [Semester 8 slides](./) -->
<!-- 5. Author 1, Author 2 and Author 3 "Research paper title" (2021). [PDF](./). -->


## Links

[//]: # ( NOTE: EDIT THIS LINKS WITH YOUR REPO DETAILS )

- [Project Repository](https://github.com/cepdnaclk/e21-4yp-XAI-for-Predicting-and-Interpreting-Compound-Flood-Drought-Transitions.git)
- [Project Page](https://cepdnaclk.github.io/e21-4yp-XAI-for-Predicting-and-Interpreting-Compound-Flood-Drought-Transitions)
- [Department of Computer Engineering](http://www.ce.pdn.ac.lk/)
- [University of Peradeniya](https://eng.pdn.ac.lk/)

[//]: # "Please refer this to learn more about Markdown syntax"
[//]: # "https://github.com/adam-p/markdown-here/wiki/Markdown-Cheatsheet"
