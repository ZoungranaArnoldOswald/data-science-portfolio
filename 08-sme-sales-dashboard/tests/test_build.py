"""The numbers embedded in the dashboard must add up to the raw sales."""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build_dashboard  # noqa: E402


def embedded():
    html = build_dashboard.build().read_text(encoding="utf-8")
    m = re.search(r"const D = (\{.*?\});\nconst MONTHS", html, re.S)
    return json.loads(m.group(1))


def test_cube_totals_match_sales():
    d = embedded()
    s = pd.read_csv(ROOT / "data" / "sales_lines.csv.gz")
    assert abs(sum(r[3] for r in d["cube"]) - s.revenue.sum()) < len(d["cube"])        # rounding only
    assert abs(sum(r[4] for r in d["cube"]) - s.gross_margin.sum()) < len(d["cube"])
    assert sum(r[2] for r in d["receipts"]) == s.receipt.nunique()


def test_heatmap_and_products_cover_all_sales():
    d = embedded()
    s = pd.read_csv(ROOT / "data" / "sales_lines.csv.gz")
    assert abs(sum(r[3] for r in d["heat"]) - s.revenue.sum()) < len(d["heat"])
    assert abs(sum(r[2] for r in d["prod"]) - s.revenue.sum()) < len(d["prod"])


def test_credit_balances_are_consistent():
    for name, sold, repaid, balance, days in embedded()["credit"]:
        assert balance == sold - repaid and days >= 0
