"""Generate a synthetic core-banking export for a West African microfinance institution.

The output mimics what an MFI's operational system would export every night:
branches, loan officers (with their assignment history), clients, products,
loans, repayment schedules and repayment transactions.

All data is SYNTHETIC. Names of towns are real places in Burkina Faso; every
institution, person and number is invented. The generator plants a few
realistic patterns so the warehouse has something to find:

* seasonal stress on agricultural loans during the lean season (June-September);
* repeat borrowers repay better than first-cycle borrowers;
* in March 2025 two experienced officers leave the Bobo-Dioulasso 2 branch and
  are replaced by new hires - the branch's portfolio quality deteriorates;
* mobile-money repayments grow steadily against cash at the counter.

Usage:  python src/generate_source_data.py --seed 42
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "source"

START, END = date(2022, 1, 1), date(2025, 12, 31)  # generation window; reporting starts Jan 2023
STRESS_BRANCH, STRESS_DATE = "BOB2", date(2025, 3, 1)

BRANCHES = [
    # code, name, city, region, zone, opened
    ("OUA1", "Ouagadougou Centre", "Ouagadougou", "Centre", "Urban", "2012-03-01"),
    ("OUA2", "Ouagadougou Tampouy", "Ouagadougou", "Centre", "Urban", "2015-06-15"),
    ("OUA3", "Ouagadougou Pissy", "Ouagadougou", "Centre", "Urban", "2019-01-10"),
    ("BOB1", "Bobo-Dioulasso Marche", "Bobo-Dioulasso", "Hauts-Bassins", "Urban", "2013-09-01"),
    ("BOB2", "Bobo-Dioulasso Colsama", "Bobo-Dioulasso", "Hauts-Bassins", "Urban", "2017-04-03"),
    ("KDG", "Koudougou", "Koudougou", "Centre-Ouest", "Peri-urban", "2014-02-17"),
    ("OHG", "Ouahigouya", "Ouahigouya", "Nord", "Peri-urban", "2016-11-07"),
    ("BFR", "Banfora", "Banfora", "Cascades", "Peri-urban", "2018-05-21"),
    ("DDG", "Dedougou", "Dedougou", "Boucle du Mouhoun", "Rural", "2018-10-01"),
    ("TKD", "Tenkodogo", "Tenkodogo", "Centre-Est", "Rural", "2019-07-15"),
    ("FDN", "Fada N'Gourma", "Fada N'Gourma", "Est", "Rural", "2020-02-03"),
    ("ZNR", "Ziniare", "Ziniare", "Plateau-Central", "Rural", "2021-03-08"),
]

# code, name, type, min, max, term_min, term_max, annual_rate, base_default_prob
PRODUCTS = [
    ("GRP", "Group solidarity loan", "Group", 50_000, 300_000, 6, 12, 0.24, 0.018),
    ("IND", "Individual micro-enterprise loan", "Individual", 200_000, 2_000_000, 10, 18, 0.22, 0.030),
    ("AGR", "Agricultural campaign loan", "Agriculture", 100_000, 800_000, 8, 10, 0.20, 0.045),
    ("SME", "Small business (PME) loan", "SME", 1_500_000, 8_000_000, 12, 24, 0.18, 0.025),
    ("SAL", "Salary advance", "Salary", 50_000, 500_000, 3, 6, 0.15, 0.008),
]

FIRST_F = ["Aminata", "Salimata", "Mariam", "Fatimata", "Awa", "Rasmata", "Adjaratou", "Bintou", "Haoua", "Pauline",
           "Odile", "Clarisse", "Assita", "Kadidia", "Safiatou", "Alimata", "Germaine", "Zenabo", "Habibou", "Nafissatou"]
FIRST_M = ["Issouf", "Boukary", "Seydou", "Moussa", "Adama", "Abdoulaye", "Ousmane", "Souleymane", "Inoussa", "Paul",
           "Hamidou", "Lassane", "Idrissa", "Karim", "Noufou", "Rasmane", "Yacouba", "Dramane", "Salif", "Ibrahim"]
LAST = ["Ouedraogo", "Sawadogo", "Kabore", "Zongo", "Compaore", "Traore", "Sanou", "Ouattara", "Kone", "Diallo",
        "Zoungrana", "Ilboudo", "Nikiema", "Tapsoba", "Kinda", "Yameogo", "Bationo", "Some", "Dabire", "Coulibaly"]
SECTORS = ["Trade", "Agriculture", "Livestock", "Food processing", "Crafts", "Services", "Transport"]


@dataclass
class Ctx:
    rng: np.random.Generator


def month_ends(start: date, end: date) -> list[date]:
    out, d = [], date(start.year, start.month, 1)
    while d <= end:
        nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        out.append(nxt - timedelta(days=1))
        d = nxt
    return out


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def person_name(rng, female: bool) -> str:
    first = rng.choice(FIRST_F if female else FIRST_M)
    return f"{first} {rng.choice(LAST)}"


def build_officers(c: Ctx) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Officers and their branch-assignment history (input for an SCD type 2 dimension)."""
    officers, assignments, n = [], [], 0
    for code, *_rest, opened in BRANCHES:
        for _ in range(3):
            n += 1
            female = c.rng.random() < 0.45
            hired = max(date.fromisoformat(opened), date(2016, 1, 1)) + timedelta(days=int(c.rng.integers(0, 700)))
            hired = min(hired, date(2022, 6, 30))
            officers.append((f"LO{n:03d}", person_name(c.rng, female), "F" if female else "M", hired.isoformat()))
            assignments.append((f"LO{n:03d}", code, START.isoformat(), None))
    # Planted event: two senior officers move from BOB2 to the new Ouagadougou Pissy desk,
    # two new hires take over BOB2's portfolio.
    bob2 = [a for a in assignments if a[1] == STRESS_BRANCH]
    for i in range(2):
        oid = bob2[i][0]
        assignments.remove(bob2[i])
        assignments.append((oid, STRESS_BRANCH, START.isoformat(), (STRESS_DATE - timedelta(days=1)).isoformat()))
        assignments.append((oid, "OUA3", STRESS_DATE.isoformat(), None))
        n += 1
        female = c.rng.random() < 0.5
        officers.append((f"LO{n:03d}", person_name(c.rng, female), "F" if female else "M", STRESS_DATE.isoformat()))
        assignments.append((f"LO{n:03d}", STRESS_BRANCH, STRESS_DATE.isoformat(), None))
    # A routine transfer elsewhere, so the SCD2 logic is exercised more than once.
    oid = [a for a in assignments if a[1] == "KDG"][0][0]
    assignments = [a for a in assignments if a[0] != oid]
    assignments += [(oid, "KDG", START.isoformat(), "2024-06-30"), (oid, "ZNR", "2024-07-01", None)]
    off = pd.DataFrame(officers, columns=["officer_id", "officer_name", "gender", "hire_date"])
    asg = pd.DataFrame(assignments, columns=["officer_id", "branch_code", "valid_from", "valid_to"])
    return off, asg.sort_values(["officer_id", "valid_from"]).reset_index(drop=True)


def officer_at(asg: pd.DataFrame, branch: str, d: date, rng) -> str:
    iso = d.isoformat()
    ok = asg[(asg.branch_code == branch) & (asg.valid_from <= iso) & (asg.valid_to.isna() | (asg.valid_to >= iso))]
    return rng.choice(ok.officer_id.to_numpy())


def build_clients(c: Ctx, n: int) -> pd.DataFrame:
    rng = c.rng
    weights = np.array([1.6, 1.3, 0.9, 1.4, 1.2, 0.9, 0.8, 0.8, 0.7, 0.7, 0.6, 0.6])
    branch = rng.choice([b[0] for b in BRANCHES], size=n, p=weights / weights.sum())
    female = rng.random(n) < 0.62
    age = np.clip(rng.normal(37, 10, n).round(), 19, 68).astype(int)
    sector = rng.choice(SECTORS, size=n, p=[0.34, 0.22, 0.08, 0.10, 0.08, 0.13, 0.05])
    # First loan in the window: density rises over time (the institution is growing).
    span = (END - START).days - 10
    # 35% of clients were already customers before 2023: they renew during the first year.
    existing = rng.random(n) < 0.30
    first = [START + timedelta(days=int(rng.integers(0, 365))) if e else START + timedelta(days=int(span * x))
             for e, x in zip(existing, rng.beta(2.0, 1.0, n))]
    onboard = [START - timedelta(days=int(rng.integers(60, 2500))) if e else f - timedelta(days=int(rng.integers(3, 30)))
               for e, f in zip(existing, first)]
    prior = np.where(existing, rng.integers(1, 4, n), 0)
    rows = []
    for i in range(n):
        rows.append((f"CL{i+1:05d}", person_name(rng, female[i]), "F" if female[i] else "M", int(age[i]),
                     sector[i], branch[i], onboard[i].isoformat(), first[i].isoformat(), int(prior[i])))
    return pd.DataFrame(rows, columns=["client_id", "client_name", "gender", "age", "sector", "branch_code",
                                       "onboard_date", "first_loan_tmp", "prior_cycles_tmp"])


def pick_product(rng, sector: str, d: date) -> int:
    p = np.array([0.38, 0.32, 0.10, 0.05, 0.15])
    if sector in ("Agriculture", "Livestock"):
        p = np.array([0.25, 0.15, 0.50, 0.02, 0.08])
        if d.month not in (4, 5, 6, 7):
            p[2] *= 0.15
    return int(rng.choice(5, p=p / p.sum()))


def build_loans(c: Ctx, clients: pd.DataFrame, asg: pd.DataFrame):
    rng = c.rng
    loans, schedule, payments = [], [], []
    days = (END - START).days
    lid = 0
    junior = set(asg.loc[asg.valid_from == STRESS_DATE.isoformat(), "officer_id"])
    for cl in clients.itertuples(index=False):
        # each client borrows 1-4 times in the window (repeat cycles)
        n_cycles = int(rng.choice([1, 2, 3, 4], p=[0.38, 0.32, 0.2, 0.10]))
        d = date.fromisoformat(cl.first_loan_tmp)
        for cyc in range(1 + cl.prior_cycles_tmp, n_cycles + 1 + cl.prior_cycles_tmp):
            if d > END:
                break
            k = pick_product(rng, cl.sector, d)
            code, _n, _t, lo, hi, tmin, tmax, rate, pd0 = PRODUCTS[k]
            principal = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
            principal = round(principal * (1 + 0.20 * min(cyc - 1, 4)) / 5000) * 5000
            principal = min(max(principal, lo), hi * 1.3)
            term = int(rng.integers(tmin, tmax + 1))
            officer = officer_at(asg, cl.branch_code, d, rng)
            lid += 1
            loan_id = f"LN{lid:06d}"
            loans.append((loan_id, cl.client_id, code, cl.branch_code, officer, d.isoformat(), principal, term, rate, cyc))

            # --- repayment behaviour -------------------------------------------------
            pd_ = pd0 * (0.65 if cyc > 1 else 1.0) * (1.25 if cl.age < 25 else 1.0)
            if officer in junior:
                pd_ *= 3.2
            defaults = rng.random() < pd_
            default_at = int(min(term, 1 + rng.geometric(0.28))) if defaults else None
            # Orphaned portfolio: loans in flight at BOB2 when the two senior officers left
            # lose their follow-up; some stop paying after the handover.
            maturity = add_months(d, term)
            if (not defaults and cl.branch_code == STRESS_BRANCH and d < STRESS_DATE < maturity
                    and rng.random() < 0.18):
                defaults = True
                first_after = next(i for i in range(1, term + 1) if add_months(d, i) >= STRESS_DATE)
                default_at = int(min(term, first_after + rng.geometric(0.45) - 1))
            r = rate / 12
            inst = principal * r / (1 - (1 + r) ** -term)
            bal = principal
            for i in range(1, term + 1):
                due = add_months(d, i)
                interest = bal * r
                princ = inst - interest if i < term else bal
                bal -= princ
                schedule.append((loan_id, i, due.isoformat(), round(princ), round(interest)))
                if default_at is not None and i >= default_at:
                    continue  # stops paying
                late_p = 0.14
                if code == "AGR" and due.month in (6, 7, 8, 9):
                    late_p = 0.38
                if cl.branch_code == STRESS_BRANCH and due >= STRESS_DATE:
                    late_p *= 2.2
                delay = 0
                if rng.random() < late_p:
                    delay = int(rng.exponential(9)) + 1
                    if rng.random() < 0.18:
                        delay += int(rng.integers(28, 75))
                else:
                    delay = -int(rng.integers(0, 4))
                paid = due + timedelta(days=delay)
                if paid > END:
                    continue
                t = (paid - START).days / days
                mm = 0.22 + 0.36 * t
                ch = rng.choice(["Mobile money", "Cash at branch", "Bank transfer"],
                                p=[mm, 1 - mm - (0.10 if code == "SME" else 0.02), 0.10 if code == "SME" else 0.02])
                payments.append((f"PY{len(payments)+1:07d}", loan_id, i, paid.isoformat(), round(princ + interest), ch))
            d = add_months(d, term) + timedelta(days=int(rng.integers(5, 90)))
            if defaults:
                break  # a defaulter does not get a new loan
    loans = pd.DataFrame(loans, columns=["loan_id", "client_id", "product_code", "branch_code", "officer_id",
                                          "disbursement_date", "principal", "term_months", "annual_rate", "loan_cycle"])
    sched = pd.DataFrame(schedule, columns=["loan_id", "installment_no", "due_date", "principal_due", "interest_due"])
    pays = pd.DataFrame(payments, columns=["payment_id", "loan_id", "installment_no", "payment_date", "amount", "channel"])
    return loans, sched, pays


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--clients", type=int, default=10000)
    args = ap.parse_args()
    c = Ctx(np.random.default_rng(args.seed))
    OUT.mkdir(parents=True, exist_ok=True)

    branches = pd.DataFrame(BRANCHES, columns=["branch_code", "branch_name", "city", "region", "zone", "opened_date"])
    products = pd.DataFrame([p[:8] for p in PRODUCTS], columns=["product_code", "product_name", "product_type",
                                                                 "min_amount", "max_amount", "min_term", "max_term",
                                                                 "annual_rate"])
    officers, assignments = build_officers(c)
    clients = build_clients(c, args.clients)
    loans, sched, pays = build_loans(c, clients, assignments)
    clients = clients.drop(columns=["first_loan_tmp", "prior_cycles_tmp"])

    for name, df in [("branches", branches), ("products", products), ("officers", officers),
                     ("officer_assignments", assignments), ("clients", clients), ("loans", loans),
                     ("repayment_schedule", sched), ("repayments", pays)]:
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name:<22}{len(df):>9,} rows")


if __name__ == "__main__":
    main()
