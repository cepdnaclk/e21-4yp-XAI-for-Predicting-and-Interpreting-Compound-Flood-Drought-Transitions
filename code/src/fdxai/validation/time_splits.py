"""
Chronological train / validation / test splits, with leakage guards.

WHY THIS FILE EXISTS
--------------------
A model must be tested on data it has never seen. For time series that means
splitting by DATE, never at random: if March 2008 is in training and April 2008
is in testing, the model has already seen the conditions that produce April, so
its score measures memory rather than skill.

Three rules are enforced here as assertions, so that breaking one stops the run
instead of quietly producing a good-looking, meaningless number.

  R1  Thresholds and index parameters (percentiles, SPI/SPEI distribution fits)
      are computed on the TRAIN block only, then applied to val and test.
  R2  Features use information up to time t. Labels may look forward.
  R3  Every station is split on the SAME date boundaries, so station A's 2019
      never trains a model that is tested on station B's 2019.

THE EMBARGO
-----------
A feature such as SPI-12 at January 2011 is built from the preceding twelve
months. If 2010 is in train and January 2011 is in validation, the validation
row is partly made of training data. So a gap ("embargo") is dropped between
train and validation, and again between validation and test. Each gap must be at
least as long as the longest accumulation window in the feature set.

USAGE
-----
    from fdxai.validation.time_splits import make_folds, fit_on_train

    for fold in make_folds(df, cfg["validation"]):
        train = df.loc[fold.train]
        test  = df.loc[fold.test]
        thr   = fit_on_train(df, fold.train, qlo=0.15, qhi=0.85, value_col="P3")
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Iterator, Sequence

import pandas as pd

__all__ = ["Fold", "make_folds", "fit_on_train", "assert_no_feature_leakage"]


# ---------------------------------------------------------------------------
# One fold
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Fold:
    """One train / validation / test division, by row index."""

    name: str
    train: pd.Index
    val: pd.Index
    test: pd.Index
    bounds: dict = field(repr=False, default_factory=dict)

    def summary(self) -> str:
        b = self.bounds
        return (f"{self.name}: train {b['train'][0]}..{b['train'][1]} ({len(self.train):,}) | "
                f"val {b['val'][0]}..{b['val'][1]} ({len(self.val):,}) | "
                f"test {b['test'][0]}..{b['test'][1]} ({len(self.test):,})")


# ---------------------------------------------------------------------------
# Building folds
# ---------------------------------------------------------------------------
def make_folds(df: pd.DataFrame, cfg: dict, date_col: str = "date") -> Iterator[Fold]:
    """Yield Fold objects described by the validation section of the config.

    Two ways to specify folds:

      explicit --  folds: [{train: [...], val: [...], test: [...]}, ...]
      rolling  --  n_folds / test_months / val_months, expanding the train
                   window and stepping the test window forward.

    Both go through the same guards.
    """
    dates = pd.to_datetime(df[date_col])
    embargo = int(cfg.get("embargo_months", 12))

    specs = cfg.get("folds") or _rolling_specs(dates, cfg)
    if not specs:
        raise ValueError("no folds: give validation.folds, or n_folds/test_months")

    for i, spec in enumerate(specs, start=1):
        yield _build_fold(f"fold{i}", dates, df.index, spec, embargo)


def _rolling_specs(dates: pd.Series, cfg: dict) -> list[dict]:
    """Rolling-origin folds: the train window grows, the test window moves on."""
    n = int(cfg.get("n_folds", 3))
    test_m = int(cfg.get("test_months", 72))
    val_m = int(cfg.get("val_months", 48))
    embargo = int(cfg.get("embargo_months", 12))

    first = dates.min().to_period("M")
    last = dates.max().to_period("M")

    specs, test_end = [], last
    for _ in range(n):
        test_start = test_end - (test_m - 1)
        val_end = test_start - embargo - 1
        val_start = val_end - (val_m - 1)
        train_end = val_start - embargo - 1
        if (train_end - first).n < 60:                  # need >= 5 yr of training
            break
        specs.append({
            "train": [str(first), str(train_end)],
            "val":   [str(val_start), str(val_end)],
            "test":  [str(test_start), str(test_end)],
        })
        test_end = test_start - 1
    if 0 < len(specs) < n:
        warnings.warn(
            f"asked for {n} folds but only {len(specs)} fit in {first}..{last}; "
            f"each fold needs at least 5 years of training data", stacklevel=3)
    return list(reversed(specs))


def _build_fold(name, dates, index, spec, embargo) -> Fold:
    def mask(block: Sequence[str]) -> pd.Series:
        start = pd.Period(str(block[0]), "M").to_timestamp()
        end = pd.Period(str(block[1]), "M").to_timestamp(how="end")
        return (dates >= start) & (dates <= end)

    tr, va, te = mask(spec["train"]), mask(spec["val"]), mask(spec["test"])
    _guard(name, dates, tr, va, te, embargo)

    return Fold(
        name=name,
        train=index[tr.values], val=index[va.values], test=index[te.values],
        bounds={k: (str(spec[k][0]), str(spec[k][1])) for k in ("train", "val", "test")},
    )


# ---------------------------------------------------------------------------
# The guards
# ---------------------------------------------------------------------------
def _guard(name, dates, tr, va, te, embargo_months) -> None:
    for a, b, label in ((tr, va, "train/val"), (tr, te, "train/test"), (va, te, "val/test")):
        overlap = int((a & b).sum())
        if overlap:
            raise AssertionError(f"{name}: {label} overlap on {overlap} rows")

    for block, label in ((tr, "train"), (va, "val"), (te, "test")):
        if not block.any():
            raise AssertionError(f"{name}: {label} block is empty - check the dates")

    # R2: train must end before val and test begin
    if dates[tr].max() >= dates[va].min():
        raise AssertionError(f"{name}: train ends after val starts")
    if dates[tr].max() >= dates[te].min():
        raise AssertionError(f"{name}: train ends after test starts")

    # the embargo itself: whole unused months between neighbouring blocks
    for a, b, before, after in ((tr, va, "train", "val"), (va, te, "val", "test")):
        gap = (dates[b].min().to_period("M") - dates[a].max().to_period("M")).n - 1
        if gap < embargo_months:
            raise AssertionError(
                f"{name}: {gap} unused months between end of {before} and start of "
                f"{after}; embargo requires {embargo_months}. Features built from "
                f"longer accumulation windows would overlap the {before} period."
            )


def assert_no_feature_leakage(features: pd.DataFrame, label_cols: Sequence[str] = ()) -> None:
    """R2: no feature may be built from information after its own row date.

    Convention: anything derived forward in time is named with a `fut_` prefix.
    Such a column is a label, never a feature.
    """
    bad = [c for c in features.columns if c.startswith("fut_") and c not in label_cols]
    if bad:
        raise AssertionError(f"future-derived columns present in features: {bad}")


# ---------------------------------------------------------------------------
# R1: fit on train only
# ---------------------------------------------------------------------------
def fit_on_train(df, train_index, qlo, qhi, value_col,
                 by=("station", "month"), date_col="date") -> pd.DataFrame:
    """Percentile thresholds computed on the TRAIN block only.

    This is the only sanctioned way to obtain thresholds. Computing them on the
    full record lets the labels see the test years.

    Returns a frame indexed by `by` with columns lo and hi.
    """
    t = df.loc[train_index].copy()
    if "month" in by:
        t["month"] = pd.to_datetime(t[date_col]).dt.month
    g = t.groupby(list(by))[value_col]
    out = pd.DataFrame({"lo": g.quantile(qlo), "hi": g.quantile(qhi)})
    thin = g.count()[lambda s: s < 10]
    if len(thin):
        print(f"  warning: {len(thin)} group(s) have under 10 training values; "
              f"their thresholds are unreliable")
    return out
