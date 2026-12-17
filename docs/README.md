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

<!-- 
DELETE THIS SAMPLE before publishing to GitHub Pages !!!
This is a sample image, to show how to add images to your page. To learn more options, please refer [this](https://projects.ce.pdn.ac.lk/docs/faq/how-to-add-an-image/)
![Sample Image](./images/sample.png) 
-->


## Abstract

This project develops an explainable artificial intelligence (XAI) framework to predict and interpret compound flood–drought transitions at the catchment scale using historical hydro-climatic records. Unlike traditional single-hazard models that rely solely on concurrent weather variables, our approach explicitly incorporates antecedent hydrological conditions—such as lagged satellite soil moisture (SMAP / ESA CCI) and prior streamflow—to capture catchment memory. We benchmark classical machine learning models (Random Forest, XGBoost) against a temporal deep learning architecture (LSTM) to evaluate predictive performance across isolated floods, droughts, and sequential transitions. Finally, post-hoc explainability techniques—including SHAP, Partial Dependence Plots (PDP), and Accumulated Local Effects (ALE)—are applied to extract dominant physical drivers, identify non-linear tipping-point thresholds, and evaluate the stability of explanations across models and time periods for decision-support applications.

## Related works

Our literature review follows a systematic **PRISMA 2020** protocol structured around the **PICOS** framework, targeting four core themes:

1. **Compound & Sequential Extremes:** Global case reviews and drought–flood abrupt alternation (DFAA) dynamics (*e.g., Barendrecht et al., 2024; Bai et al., 2023*).
2. **Antecedent Conditions & Catchment Memory:** Incorporating satellite soil moisture (SMAP L4, ESA CCI) and lagged basin states (*e.g., Pabasara et al., 2024; O et al., 2022*).
3. **Machine Learning & Deep Learning in Hydrology:** Benchmarking tree-based ensembles (Random Forest, XGBoost) against sequence models (LSTM) on multi-class hazard events.
4. **Explainable AI & Explanation Stability:** Post-hoc attribution methods (SHAP, PDP, ALE, LIME) and cross-model consistency checks in hydrological forecasting (*e.g., Ley et al., 2024; Slater et al., 2025*).

## Methodology

The research is structured into an engineering pipeline and an empirical comparative evaluation:

- **Study Area & Spatial Clipping:** Basin-scale boundary clipped to **EPSG:4326** to align gridded satellite/reanalysis datasets with local gauge stations.
- **Hazard & Event Labelling:**
  - *Drought:* Standardized Precipitation Index (**SPI-1/3/6/12**) and Streamflow Drought Index (**SDI**) with **$-2.0$** as the primary extreme threshold ($-1.5$ and $-1.0$ as sensitivity cases).
  - *Flood:* Minor, major, and critical water-level/discharge thresholds per gauging station.
  - *Target Classes (5-class monthly framing):* None, Isolated Flood, Isolated Drought, Drought-to-Flood (DTF), and Flood-to-Drought (FTD).
- **Modelling & Validation:** Chronological train/validation/test splits (with a gap buffer, no random shuffling) comparing **concurrent-only** baselines against **antecedent-aware** Random Forest, XGBoost, and LSTM models. Evaluation uses **balanced accuracy**, **macro-F1**, and **PR-AUC**.
- **Explainability & Stability Analysis:** Applying **SHAP**, **PDP**, and **ALE** to compare drivers between compound transitions and isolated events, and quantifying feature-importance stability across folds and model families.

## Experiment Setup and Implementation

- **Data Sources:** Local station rainfall and streamflow (Department of Meteorology / Department of Irrigation), complemented by global gridded products (**CHIRPS**, **ERA5-Land**, **GloFAS**, **ESA CCI** soil moisture, **GLEAM** evapotranspiration, and **NOAA ONI/DMI** climate indices).
- **Pipeline Architecture:** A config-driven daily data pipeline where each data source is defined as a single YAML/JSON entry, allowing proxy datasets to be swapped for local department records without code changes.
- **Tech Stack:** Python (`pandas`, `geopandas`, `scikit-learn`, `xgboost`, PyTorch/TensorFlow for LSTM, `shap`).

## Results and Analysis

*This section will be updated as experiments complete (Phase 1 baseline SPI-3/event counts, model ablations, isolated-vs-compound SHAP/PDP/ALE driver comparisons, and explanation-stability metrics).*

## Conclusion

*To be completed upon completion of experimental evaluation and comparative analysis.*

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
