# Code

| Folder | Purpose |
|---|---|
| configs/ | stations by zone, data-source switch, experiment settings |
| data/ | data folders (contents not committed; see data/README.md) |
| src/fdxai/ | the Python package: data, labelling, features, validation, models, explain, analysis |
| scripts/ | pipeline steps 01 to 06, run in order |
| notebooks/ | exploration and experiments |
| tests/ | unit tests, including the time-split leakage check |
| dashboard/ | prototype decision-support dashboard (RQ4) |
| results/ | figures, tables, explanations (trained models not committed) |

Setup, from this folder:

```
pip install -r requirements.txt
pip install -e .
```

Run the tests: `python -m pytest`
