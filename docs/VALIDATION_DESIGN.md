# Validation Design

Phase 0 protocol section. 

## 1. Why not a random split

Rows in this dataset are station-months, and adjacent months are strongly
dependent: soil moisture, groundwater and reservoir storage carry over. If
March 2008 sits in the training set and April 2008 in the test set, the model
has already seen the conditions that produce April. Its test score then measures
memory rather than predictive skill, and will be optimistic by a wide margin.

All splits are therefore made on **date boundaries**: the model trains on
earlier years and is tested on later ones.

## 2. Fold structure

Rolling-origin folds with an expanding training window. The training block
grows with each fold; the validation and test windows step forward.

| Fold | Train | Validation | Test |
|---|---|---|---|
| 1 | 1985-10 – 2000-12 | 2002-01 – 2005-12 | 2007-01 – 2012-12 |
| 2 | 1985-10 – 2006-12 | 2008-01 – 2011-12 | 2013-01 – 2018-12 |
| 3 | 1985-10 – 2012-12 | 2014-01 – 2017-12 | 2019-01 – 2024-12 |

Validation blocks are used for hyper-parameter choice and decision-threshold
tuning. Test blocks are read **once**, at the end, for the reported result.

Fold 2 contains the 2016–17 dry-zone drought in its test window, which gives a
known event the model is not trained on. In fold 3 the same drought falls in the
validation block, so it is not an unseen event for that fold.

## 3. The embargo

A gap of **12 unused months** separates each training block from its validation
block, and each validation block from its test block.

A feature such as SPI-12 at January 2014 is computed from the twelve months
ending in January 2014. Without a gap, early validation rows would be partly
constructed from training data, and early test rows from validation data. Both
would make scores look better than they should. The embargo must be at least as long as the longest accumulation window
in the feature set; it is set to 12 because SPI-12 and SPEI-12 are included.

If the feature set later drops to a maximum window of 6 months, the embargo may
be reduced to 6 and the folds regenerated. It must never be shorter than the
longest window.

## 4. Fitting thresholds

Percentile thresholds (15th / 85th, per station × calendar month) and the
distribution parameters of SPI/SPEI are estimated on the **training block of
each fold only**, then applied unchanged to the validation and test blocks.

Estimating them on the full record would let the labels incorporate information
from the test years. `fit_on_train()` in
`code/src/fdxai/validation/time_splits.py` is the only sanctioned route;
it warns where a station-month group has fewer than 10 training values.

## 5. Spatial handling

All stations are split on the same date boundaries. Pooling stations while
splitting them independently would let station A's 2019 train a model tested on
station B's 2019, which are correlated through shared weather systems.

## 6. Metrics

Accuracy is not reported. Transition months are roughly 3% of the record, so a
model predicting "none" everywhere would score about 97% while being useless.

**Primary:** F2, reported per class, with DTF and FTD given separately.
F2 weights recall above precision. In this application a false alarm is a
nuisance while a missed transition is the failure the project exists to avoid,
so a recall-weighted score matches the decision problem.

**Secondary:** PR-AUC per class (threshold-independent), balanced accuracy, and
macro-F1 for comparability with published work.

Per-class reporting is required throughout. A macro average over five classes
allows strong performance on "none" to conceal failure on FTD.

**Baselines reported alongside every model:**
1. Climatology — the base rate for that calendar month.
2. Persistence — next month's class equals this month's.
3. Single-feature rule — SPI-3 below a tuned threshold.

A model that does not beat all three is reported as such.

## 7. Enforcement

These rules are assertions in `code/src/fdxai/validation/time_splits.py`, not
conventions. Overlapping blocks, an insufficient embargo, an empty block, a test
window preceding its training window, or a future-derived column appearing among
the features each raise and stop the run.

Tests in `code/tests/test_time_splits.py` verify that each guard fires.

## 8. Open items

- Fold boundaries assume the record runs to 2024-12. The pipeline config
  currently ends the period at 2015-12-31; folds must be regenerated if that
  is not corrected.
- Embargo length depends on the final feature set (section 3).
- Metric choice above resolves a conflict between the task plan
  (balanced accuracy / macro-F1) and the labelling document (F2).
  To be confirmed by the supervisor.
