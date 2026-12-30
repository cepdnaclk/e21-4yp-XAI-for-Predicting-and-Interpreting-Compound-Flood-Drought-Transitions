"""Check that no test-period date appears in training data, for every split and fold.

Uses the real settings in configs/validation.yaml, on each record length the
project might end up with.
"""
from pathlib import Path

import pandas as pd
import pytest
import yaml

from fdxai.validation.time_splits import fit_on_train, make_folds

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "validation.yaml"
CFG = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["validation"]
LONGEST_WINDOW = 12     # months of history in SPI-12, the longest-memory feature

RECORDS = {
    "design_doc": ("1985-10-01", "2024-12-31"),
    "pipeline_config": ("1986-01-01", "2015-12-31"),
    "glofas": ("1997-01-01", "2022-06-30"),
}


@pytest.fixture(params=RECORDS, ids=str)
def data(request):
    """Three stations with rows shuffled, so nothing relies on row order."""
    start, end = RECORDS[request.param]
    dates = pd.date_range(start, end, freq="MS")
    df = pd.DataFrame([{"station": s, "date": d, "P3": float((i * 7 + k) % 41)}
                       for k, s in enumerate("ABC") for i, d in enumerate(dates)])
    return df.sample(frac=1, random_state=0)


@pytest.fixture
def folds(data):
    n = 2 if len(data) == 3 * 306 else 3        # only 2 folds fit the GloFAS record
    found = list(make_folds(data, {**CFG, "n_folds": n}))
    assert len(found) == n
    return found


def months(df, index):
    return df.loc[index, "date"].dt.to_period("M")


def test_no_date_is_shared_between_blocks(data, folds):
    for f in folds:
        train, val, test = (set(months(data, i)) for i in (f.train, f.val, f.test))
        assert not train & val
        assert not train & test
        assert not val & test


def test_blocks_are_in_time_order(data, folds):
    for f in folds:
        train, val, test = (months(data, i) for i in (f.train, f.val, f.test))
        assert train.max() < val.min()
        assert val.max() < test.min()


def test_feature_history_never_reaches_the_previous_block(data, folds):
    """The months behind a 12-month feature must all fall after the earlier block."""
    for f in folds:
        for earlier, later in ((f.train, f.val), (f.val, f.test)):
            oldest_month_used = months(data, later).min() - (LONGEST_WINDOW - 1)
            assert oldest_month_used > months(data, earlier).max()


def test_test_periods_do_not_overlap_across_folds(data, folds):
    seen = set()
    for f in folds:
        test = set(months(data, f.test))
        assert not seen & test
        seen |= test


def test_changing_later_data_does_not_change_thresholds(data, folds):
    """Thresholds must be identical however extreme the val and test values are."""
    for f in folds:
        before = fit_on_train(data, f.train, qlo=0.15, qhi=0.85, value_col="P3")
        changed = data.copy()
        changed.loc[~changed.index.isin(f.train), "P3"] = 1e6
        after = fit_on_train(changed, f.train, qlo=0.15, qhi=0.85, value_col="P3")
        pd.testing.assert_frame_equal(before, after)
