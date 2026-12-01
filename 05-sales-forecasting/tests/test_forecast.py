"""Guard-rails for the forecasting code."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forecast as f  # noqa: E402
from generate_sales import calendar  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(ROOT / "data" / "weekly_sales.csv", parse_dates=["week"])


def test_calendar_flags_ramadan_2025():
    cal = calendar("2025-02-23", "2025-04-13")
    r = cal.set_index("week")
    assert r.loc["2025-03-02", "ramadan_share"] == pytest.approx(2 / 7, abs=0.01)   # starts Sat 1 March
    assert r.loc["2025-03-16", "ramadan_share"] == 1
    assert r.loc["2025-04-06", "korite_week"] == 1                                  # Korité on 31 March


def test_no_future_leakage(df):
    """A forecast must not change when the future actuals change."""
    train, test = df.iloc[:200], df.iloc[200:213].copy()
    a = f.predict_all(train, test)
    test["cases_sold"] = 0
    b = f.predict_all(train, test)
    for m in f.MODELS:
        np.testing.assert_allclose(a[m], b[m])


def test_models_return_positive_forecasts_of_the_right_length(df):
    p = f.predict_all(df.iloc[:200], df.iloc[200:213])
    for m in f.MODELS:
        assert len(p[m]) == 13 and (p[m] > 0).all()


def test_ensemble_beats_the_spreadsheet_method(df):
    s = f.scores(f.backtest(df))
    assert s.loc["ensemble", "WAPE"] < 0.7 * s.loc["seasonal_naive", "WAPE"]
    assert s.loc["sarimax", "WAPE holiday weeks"] < s.loc["seasonal_naive", "WAPE holiday weeks"]
