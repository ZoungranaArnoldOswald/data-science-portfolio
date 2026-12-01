"""Cleaning rules, leakage-free RFM features and segment naming."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import segmentation as s  # noqa: E402


def toy():
    rows = [  # Invoice, StockCode, Quantity, InvoiceDate, Price, Customer ID, Country
        ("1", "A", 2, "2011-01-10", 5.0, 1.0, "UK"), ("2", "A", 1, "2011-08-20", 10.0, 1.0, "UK"),
        ("C3", "A", -1, "2011-08-21", 10.0, 1.0, "UK"),                 # cancellation
        ("4", "POST", 1, "2011-08-22", 30.0, 1.0, "UK"),                # postage, not a product
        ("5", "X2", 3, "2011-06-01", 4.0, None, "UK"),                   # no customer id
        ("6", "X2", 1, "2011-10-01", 50.0, 1.0, "UK"),                   # after the snapshot
        ("7", "X2", 5, "2011-03-01", 2.0, 2.0, "France"),
    ]
    return pd.DataFrame(rows, columns=["Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "Customer ID",
                                       "Country"]).assign(Description="x")


def test_cleaning_rules():
    c = s.clean(toy())
    assert set(c.Invoice) == {"1", "2", "6", "7"}


def test_rfm_uses_only_the_past():
    f = s.rfm(s.clean(toy()), s.SNAPSHOT)
    assert f.loc[1, "frequency"] == 2 and f.loc[1, "monetary"] == 20.0          # invoice 6 is in the future
    assert f.loc[1, "recency_days"] == (s.SNAPSHOT - pd.Timestamp("2011-08-20")).days


def test_future_window():
    fut = s.future(s.clean(toy()), s.SNAPSHOT)
    assert fut.loc[1, "next_revenue"] == 50.0 and 2 not in fut.index


def test_segment_names_follow_profiles():
    p = pd.DataFrame({"recency_days": [10, 200, 40, 60, 30], "frequency": [9, 1, 1, 2, 3],
                      "monetary": [4000, 200, 250, 900, 800], "avg_order": [400, 190, 200, 600, 260],
                      "tenure_days": [270, 210, 60, 140, 220]})
    n = s.name_segments(p)
    assert n[0] == "Champions" and n[1] == "Dormant" and n[2] == "New customers"
    assert n[3] == "Big-basket occasionals" and n[4] == "Loyal regulars"
