"""KPI layer shared by the Streamlit app, the static report and the tests.

The eight KPIs tracked for every branch and relationship manager (RM):

    1. Customer deposits          end-of-period balance
    2. Loans outstanding          end-of-period balance
    3. Net banking income (NBI)   sum over the period
    4. New accounts opened        sum over the period
    5. Active customer rate       active customers / customers, end of period
    6. NPL ratio                  non-performing loans / loans outstanding, end of period
    7. Cross-sell ratio           products held / customers, end of period
    8. Target achievement         average achievement on 4 objectives, each capped at 150%
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

STOCKS = ["deposits", "loans", "npl_amount", "customers", "active_customers", "products_held"]
FLOWS = ["net_banking_income", "fee_income", "new_accounts"]
TARGETS = ["deposits", "loans", "net_banking_income", "new_accounts"]
SCORE_WEIGHTS = {  # composite performance score (percentile ranks)
    "net_banking_income": 0.30, "deposit_growth": 0.15, "loan_growth": 0.10,
    "new_accounts": 0.10, "npl_ratio": 0.20, "cross_sell": 0.15,
}
HIGHER_IS_BETTER = {"npl_ratio": False}
TARGET_CAP = 1.5


def load() -> pd.DataFrame:
    perf = pd.read_csv(DATA / "monthly_performance.csv", parse_dates=["month"])
    rms = pd.read_csv(DATA / "managers.csv")
    br = pd.read_csv(DATA / "branches.csv")
    return perf.merge(rms, on="manager_id").merge(br, on="branch_code")


def safe_div(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(b == 0, np.nan, a / b)
    return r if r.shape else float(r)


def aggregate(df: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    """Aggregate a period: stocks at the last month, flows summed, targets matched the same way."""
    by = by or []
    last = df[df.month == df.month.max()]
    g_last = last.groupby(by) if by else last.groupby(lambda _: 0)
    g_all = df.groupby(by) if by else df.groupby(lambda _: 0)
    stocks = g_last[STOCKS + ["target_deposits", "target_loans"]].sum()
    flows = g_all[FLOWS + ["target_net_banking_income", "target_new_accounts"]].sum()
    out = stocks.join(flows)
    out["active_rate"] = safe_div(out.active_customers, out.customers)
    out["npl_ratio"] = safe_div(out.npl_amount, out.loans)
    out["cross_sell"] = safe_div(out.products_held, out.customers)
    ach = [np.minimum(safe_div(out[c], out[f"target_{c}"]), TARGET_CAP) for c in TARGETS]
    out["target_achievement"] = np.nanmean(np.vstack(ach), axis=0)
    return out.reset_index(drop=not by)


def growth(df: pd.DataFrame, col: str, by: list[str], start, end) -> pd.Series:
    a = df[df.month == start].groupby(by)[col].sum()
    b = df[df.month == end].groupby(by)[col].sum()
    return pd.Series(safe_div(b, a) - 1, index=b.index)


def manager_scorecard(df: pd.DataFrame) -> pd.DataFrame:
    """One row per RM with the 8 KPIs, growth over the period and a 0-100 composite score.

    The score ranks each RM against peers of the SAME segment, so a retail RM is not
    penalised for not having corporate-sized balances.
    """
    keys = ["manager_id", "manager_name", "branch_code", "branch_name", "region", "segment", "tenure_months"]
    sc = aggregate(df, keys)
    start, end = df.month.min(), df.month.max()
    for col, name in [("deposits", "deposit_growth"), ("loans", "loan_growth")]:
        g = growth(df, col, ["manager_id"], start, end)
        sc[name] = sc.manager_id.map(g)
    score = np.zeros(len(sc))
    for col, w in SCORE_WEIGHTS.items():
        pct = sc.groupby("segment")[col].rank(pct=True, ascending=HIGHER_IS_BETTER.get(col, True))
        score += w * pct.fillna(0.5).to_numpy()
    sc["score"] = (100 * score).round(1)
    sc["quartile"] = pd.qcut(sc.score.rank(method="first"), 4, labels=["Q4", "Q3", "Q2", "Q1"])
    return sc.sort_values("score", ascending=False).reset_index(drop=True)


def branch_scorecard(df: pd.DataFrame) -> pd.DataFrame:
    sc = aggregate(df, ["branch_code", "branch_name", "region", "branch_type"])
    start, end = df.month.min(), df.month.max()
    for col, name in [("deposits", "deposit_growth"), ("loans", "loan_growth")]:
        sc[name] = sc.branch_code.map(growth(df, col, ["branch_code"], start, end))
    return sc.sort_values("net_banking_income", ascending=False).reset_index(drop=True)


def pareto_share(values: pd.Series, top: float = 0.2) -> float:
    """Share of the total produced by the top `top` fraction of contributors."""
    v = values.sort_values(ascending=False)
    k = max(1, int(round(len(v) * top)))
    return float(v.head(k).sum() / v.sum())
