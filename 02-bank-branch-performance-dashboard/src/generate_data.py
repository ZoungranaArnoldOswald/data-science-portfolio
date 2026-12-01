"""Generate 24 months of synthetic performance data for a commercial bank network.

One row per relationship manager per month: balances, production, income,
customers and targets. Branch names are real towns in Senegal; the bank, the
managers and every figure are invented.

Planted patterns (for the analysis to find):
* a strong Pareto effect - a minority of managers produce most of the income;
* experience, not portfolio size, drives credit quality;
* one fast-growing branch (Touba) buys its growth with a rising NPL ratio;
* managers who cross-sell more earn more income per customer.

Usage:  python src/generate_data.py --seed 7
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"

BRANCHES = [  # code, name, region, type
    ("DKP", "Dakar Plateau", "Dakar", "Flagship"), ("DKA", "Dakar Almadies", "Dakar", "Urban"),
    ("DKM", "Dakar Medina", "Dakar", "Urban"), ("DKG", "Guediawaye", "Dakar", "Urban"),
    ("RUF", "Rufisque", "Dakar", "Urban"), ("THS", "Thies", "Thies", "Regional"),
    ("MBR", "Mbour", "Thies", "Regional"), ("TBA", "Touba", "Diourbel", "Regional"),
    ("KLK", "Kaolack", "Kaolack", "Regional"), ("STL", "Saint-Louis", "Saint-Louis", "Regional"),
    ("ZIG", "Ziguinchor", "Ziguinchor", "Regional"), ("TMB", "Tambacounda", "Tambacounda", "Regional"),
]
SEGMENTS = {  # customers, avg deposit / customer, avg loan / customer (XOF), income margin
    "Retail": (420, 1.1e6, 0.55e6, 0.050),
    "Professionals & SME": (150, 6.5e6, 5.0e6, 0.062),
    "Corporate": (35, 95e6, 80e6, 0.038),
}
FIRST = ["Moussa", "Awa", "Cheikh", "Fatou", "Mamadou", "Aminata", "Ibrahima", "Khady", "Ousmane", "Ndeye",
         "Abdoulaye", "Mariama", "Babacar", "Coumba", "Serigne", "Astou", "Pape", "Rokhaya", "Modou", "Bineta"]
LAST = ["Diop", "Ndiaye", "Fall", "Sow", "Gueye", "Ba", "Sy", "Faye", "Diallo", "Mbaye", "Sarr", "Cisse",
        "Kane", "Thiam", "Diouf", "Seck", "Ndour", "Toure", "Camara", "Niang"]


def managers(rng) -> pd.DataFrame:
    rows, n = [], 0
    for code, _name, _region, btype in BRANCHES:
        mix = {"Flagship": [3, 2, 3], "Urban": [3, 2, 1], "Regional": [3, 1, 0]}[btype]
        for seg, k in zip(SEGMENTS, mix):
            for _ in range(k):
                n += 1
                tenure = int(np.clip(rng.gamma(2.2, 30), 3, 240))  # months in the job at Jan 2024
                skill = rng.normal(0, 1)
                rows.append((f"RM{n:03d}", f"{rng.choice(FIRST)} {rng.choice(LAST)}", code, seg, tenure, skill))
    return pd.DataFrame(rows, columns=["manager_id", "manager_name", "branch_code", "segment", "tenure_months", "skill_latent"])


def monthly(rng, rms: pd.DataFrame) -> pd.DataFrame:
    months = pd.period_range("2024-01", "2025-12", freq="M")
    out = []
    for rm in rms.itertuples(index=False):
        n_cust, dep_pc, loan_pc, margin = SEGMENTS[rm.segment]
        # Pareto: book size is log-normal, amplified by skill
        scale = float(np.exp(rng.normal(0, 0.55) + 0.35 * rm.skill_latent))
        growth = 0.012 + 0.006 * rm.skill_latent + (0.022 if rm.branch_code == "TBA" else 0.0)
        cust = n_cust * scale
        exp_factor = min(rm.tenure_months, 120) / 120
        npl_base = 0.08 - 0.045 * exp_factor - 0.008 * rm.skill_latent + rng.normal(0, 0.018)
        cross_sell = np.clip(1.6 + 0.25 * rm.skill_latent + 0.4 * exp_factor + rng.normal(0, 0.25), 1.05, 3.6)
        pricing = float(np.exp(rng.normal(0, 0.22)))  # RM-specific pricing / fee discipline
        for i, m in enumerate(months):
            season = 1 + 0.04 * np.sin(2 * np.pi * (m.month - 3) / 12)
            cust *= 1 + growth / 2 + rng.normal(0, 0.004)
            deposits = cust * dep_pc * season * (1 + rng.normal(0, 0.03))
            loans = cust * loan_pc * (1 + 0.6 * max(growth - 0.012, 0) * i) * (1 + rng.normal(0, 0.03))
            npl = npl_base + (0.0025 * i if rm.branch_code == "TBA" else 0) + rng.normal(0, 0.006)
            npl = float(np.clip(npl, 0.004, 0.30))
            income = (loans * margin * (1 - npl) + deposits * 0.012) / 12 * (0.75 + 0.18 * cross_sell) * pricing
            fees = income * (0.18 + 0.05 * (cross_sell - 1.6))
            active_rate = float(np.clip(0.62 + 0.05 * rm.skill_latent + 0.06 * exp_factor + rng.normal(0, 0.02), 0.35, 0.95))
            new_acc = max(0, int(rng.poisson(cust * (0.018 + growth))))
            out.append(dict(
                month=m.to_timestamp().date().isoformat(), manager_id=rm.manager_id,
                customers=round(cust), active_customers=round(cust * active_rate),
                products_held=round(cust * cross_sell), new_accounts=new_acc,
                deposits=round(deposits, -3), loans=round(loans, -3), npl_amount=round(loans * npl, -3),
                net_banking_income=round(income + fees, -3), fee_income=round(fees, -3),
            ))
    df = pd.DataFrame(out)
    # Targets: set once a year from the previous level + a growth objective (as banks do)
    t = df.merge(rms[["manager_id"]], on="manager_id")
    t["year"] = t.month.str[:4]
    base = t.groupby(["manager_id", "year"])[["deposits", "loans", "net_banking_income", "new_accounts"]].transform("first")
    obj = np.where(t.year == "2024", 1.10, 1.12)
    for col in ["deposits", "loans", "net_banking_income", "new_accounts"]:
        noise = rng.normal(1, 0.04, len(t))
        df[f"target_{col}"] = (base[col] * obj * noise).round(-3 if col != "new_accounts" else 0)
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    OUT.mkdir(exist_ok=True)
    branches = pd.DataFrame(BRANCHES, columns=["branch_code", "branch_name", "region", "branch_type"])
    rms = managers(rng)
    perf = monthly(rng, rms)
    branches.to_csv(OUT / "branches.csv", index=False)
    rms.drop(columns="skill_latent").to_csv(OUT / "managers.csv", index=False)
    perf.to_csv(OUT / "monthly_performance.csv", index=False)
    print(f"{len(branches)} branches, {len(rms)} managers, {len(perf):,} manager-months")


if __name__ == "__main__":
    main()
