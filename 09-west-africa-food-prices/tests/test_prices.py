"""Checks on the processed national price series."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import analysis as a  # noqa: E402


@pytest.fixture(scope="module")
def n():
    return pd.read_csv(ROOT / "data" / "national_monthly_prices.csv", parse_dates=["month"])


def test_index_is_100_on_average_in_2019(n):
    m = n[n.month.dt.year == 2019].groupby(["country", "item"]).index_2019.mean()
    assert m.between(99.99, 100.01).all()


def test_one_row_per_country_item_month(n):
    assert not n.duplicated(["country", "item", "month"]).any()


def test_prices_are_plausible_xof_per_kg(n):
    assert n.price.between(30, 2000).all()                        # staples cost tens to hundreds of XOF/kg


def test_commodity_names_are_harmonised():
    assert set(a.COMMODITY.values()) == {"Millet", "Maize", "Sorghum", "Imported rice"}


@pytest.mark.skipif(not (ROOT / "data" / "raw" / "wfp_food_prices_bfa.csv").exists(),
                    reason="raw WFP files not downloaded (run src/download_wfp.py)")
def test_national_series_is_the_median_of_markets():
    d = a.load()
    x = d[(d.country == "Burkina Faso") & (d["item"] == "Millet") & (d.month == "2025-01-01")]
    nat = a.national(d)
    v = nat[(nat.country == "Burkina Faso") & (nat["item"] == "Millet") & (nat.month == "2025-01-01")].price.iloc[0]
    assert v == pytest.approx(x.price.median())
