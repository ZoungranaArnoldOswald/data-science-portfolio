"""Unit tests for the KPI layer: the numbers on the dashboard must be right."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kpis  # noqa: E402


def toy() -> pd.DataFrame:
    """Two RMs, two months - small enough to compute by hand."""
    rows = []
    for m, k in [("2025-01-01", 1.0), ("2025-02-01", 1.1)]:
        for rm, seg, scale in [("RM1", "Retail", 1.0), ("RM2", "Retail", 2.0)]:
            rows.append(dict(month=pd.Timestamp(m), manager_id=rm, manager_name=rm, branch_code="B1",
                             branch_name="Branch 1", region="R", branch_type="Urban", segment=seg, tenure_months=12,
                             customers=100 * scale, active_customers=60 * scale, products_held=180 * scale,
                             new_accounts=10 * scale, deposits=1000 * scale * k, loans=800 * scale * k,
                             npl_amount=40 * scale * k, net_banking_income=50 * scale, fee_income=10 * scale,
                             target_deposits=1000 * scale, target_loans=1000 * scale,
                             target_net_banking_income=50 * scale, target_new_accounts=20 * scale))
    return pd.DataFrame(rows)


def test_stocks_use_last_month_and_flows_are_summed():
    a = kpis.aggregate(toy()).iloc[0]
    assert a.deposits == pytest.approx(3000 * 1.1)          # last month only
    assert a.net_banking_income == pytest.approx(300)       # 2 months x (50 + 100)
    assert a.new_accounts == pytest.approx(60)


def test_ratios():
    a = kpis.aggregate(toy()).iloc[0]
    assert a.npl_ratio == pytest.approx(0.05)
    assert a.active_rate == pytest.approx(0.6)
    assert a.cross_sell == pytest.approx(1.8)


def test_target_achievement_is_capped():
    df = toy()
    df["target_new_accounts"] = 1                           # absurdly low target
    a = kpis.aggregate(df).iloc[0]
    # deposits 1.1, loans 0.88, NBI 1.0, new accounts capped at 1.5
    assert a.target_achievement == pytest.approx(np.mean([1.1, 0.88, 1.0, kpis.TARGET_CAP]))


def test_division_by_zero_gives_nan_not_crash():
    df = toy()
    df["loans"] = 0
    assert np.isnan(kpis.aggregate(df).iloc[0].npl_ratio)


def test_scorecard_scores_are_bounded_and_ranked():
    sc = kpis.manager_scorecard(kpis.load())
    assert sc.score.between(0, 100).all()
    assert sc.score.is_monotonic_decreasing
    assert set(sc.quartile.unique()) == {"Q1", "Q2", "Q3", "Q4"}


def test_branch_totals_match_network_total():
    df = kpis.load()
    df = df[df.month.dt.year == 2025]
    assert kpis.branch_scorecard(df).net_banking_income.sum() == pytest.approx(df.net_banking_income.sum())


def test_pareto_share():
    assert kpis.pareto_share(pd.Series([10, 0, 0, 0, 0])) == 1.0
    assert kpis.pareto_share(pd.Series([1] * 10)) == pytest.approx(0.2)
