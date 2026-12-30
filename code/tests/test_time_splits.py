"""Tests for the validation guards.

These check that the guards FIRE, not just that the happy path works.
A guard that never fails is not a guard.
"""
import pandas as pd
import pytest

from fdxai.validation.time_splits import (
    Fold, assert_no_feature_leakage, fit_on_train, make_folds,
)


@pytest.fixture
def df():
    dates = pd.date_range("1985-10-01", "2024-12-31", freq="MS")
    rows = [{"station": s, "date": d, "P3": (i % 37) * 3.0}
            for s in ("A", "B", "C") for i, d in enumerate(dates)]
    return pd.DataFrame(rows)


# --- happy path ------------------------------------------------------------
def test_rolling_folds_are_built(df):
    folds = list(make_folds(df, {"n_folds": 3, "test_months": 72,
                                 "val_months": 48, "embargo_months": 12}))
    assert len(folds) == 3
    for f in folds:
        assert len(f.train) and len(f.val) and len(f.test)
        assert df.loc[f.train, "date"].max() < df.loc[f.test, "date"].min()


def test_rolling_folds_leave_embargo_between_all_blocks(df):
    folds = list(make_folds(df, {"n_folds": 3, "test_months": 72,
                                 "val_months": 48, "embargo_months": 12}))
    assert len(folds) == 3
    for f in folds:
        train, val, test = (df.loc[i, "date"].dt.to_period("M")
                            for i in (f.train, f.val, f.test))
        assert (val.min() - train.max()).n - 1 == 12
        assert (test.min() - val.max()).n - 1 == 12
    assert folds[-1].bounds == {"train": ("1985-10", "2012-12"),
                                "val": ("2014-01", "2017-12"),
                                "test": ("2019-01", "2024-12")}


def test_warns_when_fewer_folds_fit_than_requested(df):
    short = df[(df["date"] >= "1997-01-01") & (df["date"] <= "2022-06-30")]
    with pytest.warns(UserWarning, match="asked for 3 folds but only 2 fit"):
        folds = list(make_folds(short, {"n_folds": 3, "test_months": 72,
                                        "val_months": 48, "embargo_months": 12}))
    assert len(folds) == 2


def test_all_stations_share_boundaries(df):
    """R3: each block must contain the same date set for every station."""
    fold = next(make_folds(df, {"n_folds": 1, "test_months": 72,
                                "val_months": 48, "embargo_months": 12}))
    per_station = df.loc[fold.test].groupby("station")["date"].agg(["min", "max"])
    assert per_station["min"].nunique() == 1
    assert per_station["max"].nunique() == 1


# --- the guards must fire --------------------------------------------------
def test_overlapping_blocks_are_rejected(df):
    bad = {"embargo_months": 0, "folds": [
        {"train": ["1990-01", "2010-12"],
         "val":   ["2009-01", "2012-12"],      # overlaps train
         "test":  ["2015-01", "2020-12"]}]}
    with pytest.raises(AssertionError, match="overlap"):
        list(make_folds(df, bad))


def test_short_train_val_embargo_is_rejected(df):
    bad = {"embargo_months": 12, "folds": [
        {"train": ["1990-01", "2010-12"],
         "val":   ["2011-12", "2014-12"],      # 11 unused months: one short
         "test":  ["2016-01", "2020-12"]}]}
    with pytest.raises(AssertionError, match="end of train and start of val"):
        list(make_folds(df, bad))


def test_short_val_test_embargo_is_rejected(df):
    bad = {"embargo_months": 12, "folds": [
        {"train": ["1990-01", "2010-12"],
         "val":   ["2012-01", "2014-12"],
         "test":  ["2015-12", "2020-12"]}]}    # 11 unused months: one short
    with pytest.raises(AssertionError, match="end of val and start of test"):
        list(make_folds(df, bad))


def test_exact_embargo_is_accepted(df):
    ok = {"embargo_months": 12, "folds": [
        {"train": ["1990-01", "2010-12"],
         "val":   ["2012-01", "2014-12"],
         "test":  ["2016-01", "2020-12"]}]}
    assert len(list(make_folds(df, ok))) == 1


def test_test_before_train_is_rejected(df):
    bad = {"embargo_months": 0, "folds": [
        {"train": ["2010-01", "2020-12"],
         "val":   ["2021-01", "2022-12"],
         "test":  ["1995-01", "1999-12"]}]}    # test is in the past
    with pytest.raises(AssertionError):
        list(make_folds(df, bad))


def test_empty_block_is_rejected(df):
    bad = {"embargo_months": 0, "folds": [
        {"train": ["1990-01", "2000-12"],
         "val":   ["2002-01", "2003-12"],
         "test":  ["2050-01", "2055-12"]}]}    # no such rows
    with pytest.raises(AssertionError, match="empty"):
        list(make_folds(df, bad))


def test_future_columns_rejected_as_features():
    feats = pd.DataFrame({"spi3": [1.0], "fut_class": ["DTF"]})
    with pytest.raises(AssertionError, match="future-derived"):
        assert_no_feature_leakage(feats)
    assert_no_feature_leakage(feats, label_cols=["fut_class"])   # allowed as label


# --- R1 --------------------------------------------------------------------
def test_thresholds_use_training_rows_only(df):
    fold = next(make_folds(df, {"n_folds": 1, "test_months": 72,
                                "val_months": 48, "embargo_months": 12}))
    thr = fit_on_train(df, fold.train, qlo=0.15, qhi=0.85, value_col="P3")
    manual = (df.loc[fold.train].assign(month=lambda d: d["date"].dt.month)
                .groupby(["station", "month"])["P3"].quantile(0.15))
    pd.testing.assert_series_equal(thr["lo"], manual, check_names=False)
    assert (thr["lo"] <= thr["hi"]).all()
