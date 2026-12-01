"""Synthetic loan applications of a West African microfinance institution, 2023-2025.

Each row is an approved loan with what was known at application time and
whether it defaulted (90+ days past due within 12 months).

Besides classic credit variables, applicants may have shared their mobile-money
history (with consent) - the "alternative data" that can score clients who have
no credit history. The generating model is known, so the scorecard can be
checked against it. Gender is recorded only to audit fairness; it plays no
role in the true risk and is never used by the models.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main(n: int = 9000, seed: int = 5) -> None:
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"application_id": [f"A{i:05d}" for i in range(1, n + 1)]})
    d["application_date"] = pd.to_datetime("2023-01-01") + pd.to_timedelta(
        np.sort(rng.integers(0, 3 * 365, n)), unit="D")
    d["gender"] = rng.choice(["F", "M"], n, p=[0.6, 0.4])
    d["age"] = np.clip(rng.normal(38, 10, n).round(), 19, 70).astype(int)
    d["sector"] = rng.choice(["Trade", "Agriculture", "Services", "Crafts", "Transport", "Food processing"], n,
                             p=[0.38, 0.2, 0.16, 0.1, 0.07, 0.09])
    d["region"] = rng.choice(["Urban", "Peri-urban", "Rural"], n, p=[0.45, 0.3, 0.25])
    d["loan_cycle"] = rng.choice([1, 2, 3, 4, 5], n, p=[0.38, 0.25, 0.17, 0.11, 0.09])
    d["years_in_business"] = np.clip(rng.gamma(2.0, 2.6, n), 0.2, 35).round(1)
    d["monthly_revenue"] = np.round(np.exp(rng.normal(np.log(420_000), 0.7, n)), -3)
    d["loan_amount"] = np.round(np.clip(d.monthly_revenue * rng.uniform(0.5, 3.2, n), 50_000, 6_000_000), -4)
    d["term_months"] = rng.choice([6, 9, 12, 18, 24], n, p=[0.2, 0.2, 0.35, 0.15, 0.1])
    rate = 0.24 / 12
    d["installment"] = (d.loan_amount * rate / (1 - (1 + rate) ** -d.term_months)).round(-2)
    d["existing_debt"] = np.where(rng.random(n) < 0.3, np.round(d.monthly_revenue * rng.uniform(0.2, 2, n), -3), 0)
    d["debt_service_ratio"] = ((d.installment + d.existing_debt * 0.1) / d.monthly_revenue).round(3)
    d["group_loan"] = (rng.random(n) < 0.35).astype(int)
    d["has_guarantor"] = (rng.random(n) < 0.45).astype(int)
    prev = np.where(d.loan_cycle > 1, rng.choice([0, 5, 20, 45, 90], n, p=[0.55, 0.2, 0.13, 0.08, 0.04]), np.nan)
    d["prev_max_days_late"] = prev
    mm = rng.random(n) < 0.72                     # 72% shared their mobile-money statement
    d["mm_months_active"] = np.where(mm, np.clip(rng.gamma(3, 9, n), 1, 96).round(), np.nan)
    d["mm_avg_monthly_inflow"] = np.where(mm, np.round(d.monthly_revenue * np.exp(rng.normal(-0.4, 0.5, n)), -3),
                                          np.nan)
    d["mm_inflow_volatility"] = np.where(mm, np.clip(rng.gamma(2.5, 0.18, n), 0.05, 2.5).round(2), np.nan)
    d["mm_months_with_overdraft_fee"] = np.where(mm, rng.poisson(0.8, n), np.nan)

    # ---- true risk (log-odds). The mobile-money term is centred: sharing the data is neutral on average.
    mm_raw = (1.5 * (d.mm_inflow_volatility - 0.45) + 0.4 * d.mm_months_with_overdraft_fee
              - 0.025 * (np.clip(d.mm_months_active, 0, 48) - 24) - 0.6 * np.log(d.mm_avg_monthly_inflow / d.monthly_revenue))
    mm_term = np.where(mm, mm_raw - np.nanmean(mm_raw), 0.25)   # non-sharers are slightly riskier on average
    z = (-3.35
         + 4.0 * np.clip(d.debt_service_ratio - 0.22, 0, None)
         - 0.06 * np.clip(d.years_in_business, 0, 15)
         + np.select([d.loan_cycle == 1, d.loan_cycle == 2], [0.45, 0.15], -0.25)
         + np.nan_to_num(np.select([prev >= 60, prev >= 30, prev >= 15], [2.0, 1.2, 0.55], 0))
         - 0.35 * d.group_loan - 0.2 * d.has_guarantor
         + 0.35 * (d.sector == "Agriculture") + 0.15 * (d.region == "Rural")
         + 0.012 * np.abs(d.age - 40)
         + mm_term
         + np.where((d.application_date >= "2025-01-01") & (d.sector == "Agriculture"), 0.3, 0)  # 2025 drought shock
         + rng.normal(0, 0.35, n))
    d["defaulted"] = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    if __name__ == "__main__" and "--oracle" in __import__("sys").argv:
        from sklearn.metrics import roc_auc_score
        print("oracle AUC", round(roc_auc_score(d.defaulted, z), 3))
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    d.drop(columns=["installment"]).to_csv(out / "loan_applications.csv", index=False)
    print(f"{n} applications, default rate {d.defaulted.mean():.1%} "
          f"(2025: {d[d.application_date >= '2025-01-01'].defaulted.mean():.1%})")


if __name__ == "__main__":
    main()
