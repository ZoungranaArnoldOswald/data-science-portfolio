"""Synthetic mobile-money transactions for a West African operator (6 months, 2025).

Users, agents and merchants transact as they do in WAEMU markets: cash-in at an
agent, person-to-person transfers, merchant and bill payments, airtime, cash-out.
Three fraud patterns are injected and labelled, so detection can be measured:

    takeover     a hijacked account empties itself in a burst of night-time transfers
                 to new recipients;
    mule         accounts that receive money from many unrelated victims, then cash out fast;
    structuring  repeated transfers just under the 200,000 XOF per-transaction limit.

Everything is SYNTHETIC. Amounts are in XOF.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START, MONTHS = pd.Timestamp("2025-01-01"), 6
LIMIT = 200_000
TYPES = {  # type: (monthly rate by activity tier low/mid/high, log-mean amount, log-sd)
    "cash_in": ((1.2, 2.5, 5.0), np.log(20_000), 0.8),
    "p2p": ((0.8, 2.5, 6.0), np.log(9_000), 0.9),
    "merchant": ((0.2, 1.2, 4.0), np.log(3_500), 0.8),
    "bill": ((0.1, 0.6, 1.5), np.log(12_000), 0.5),
    "airtime": ((1.0, 3.0, 6.0), np.log(700), 0.6),
    "cash_out": ((0.8, 1.6, 3.0), np.log(18_000), 0.8),
}
REGIONS = ["Abidjan", "Bouake", "Daloa", "Korhogo", "San-Pedro", "Yamoussoukro"]


def fee(kind: str, amount: np.ndarray) -> np.ndarray:
    """Tariff: cash-out 1% (min 100), P2P 0.5% above 5,000, payments and airtime free."""
    f = np.zeros(len(amount))
    f = np.where(kind == "cash_out", np.maximum(100, 0.01 * amount), f)
    f = np.where((kind == "p2p") & (amount > 5000), 0.005 * amount, f)
    return np.round(f)


def main(n_users: int = 15_000, seed: int = 9) -> None:
    rng = np.random.default_rng(seed)
    users = pd.DataFrame({"user_id": [f"U{i:05d}" for i in range(n_users)]})
    users["region"] = rng.choice(REGIONS, n_users, p=[0.42, 0.14, 0.11, 0.1, 0.12, 0.11])
    users["age_band"] = rng.choice(["18-24", "25-34", "35-44", "45+"], n_users, p=[0.27, 0.36, 0.22, 0.15])
    users["tier"] = rng.choice([0, 1, 2], n_users, p=[0.5, 0.35, 0.15])
    # sign-up: a third before 2025, the rest join month by month (growth)
    join_m = np.where(rng.random(n_users) < 0.35, -1, rng.integers(0, MONTHS, n_users))
    users["signup_month"] = join_m
    life = rng.geometric(0.18, n_users)                         # months of activity before going dormant
    agents = pd.DataFrame({"agent_id": [f"AG{i:03d}" for i in range(320)],
                           "region": rng.choice(REGIONS, 320, p=[0.4, 0.14, 0.12, 0.1, 0.12, 0.12])})
    agents["float_xof"] = np.round(rng.lognormal(np.log(900_000), 0.45, 320), -3)
    merchants = [f"M{i:04d}" for i in range(600)]

    rows = []
    uid = users.user_id.to_numpy()
    for m in range(MONTHS):
        active = (users.signup_month <= m) & (m - np.maximum(users.signup_month, 0) < life)
        mstart = START + pd.DateOffset(months=m)
        days = (mstart + pd.DateOffset(months=1) - mstart).days
        growth = 1 + 0.04 * m
        for kind, (rates, mu, sd) in TYPES.items():
            lam = np.array(rates)[users.tier.to_numpy()] * active.to_numpy() * growth
            if kind == "merchant":
                lam *= 1 + 0.12 * m                                 # merchant payments take off
            k = rng.poisson(lam)
            who = np.repeat(np.arange(n_users), k)
            n = len(who)
            ts = mstart + pd.to_timedelta(rng.uniform(0, days, n), unit="D")
            hour_shift = rng.normal(13, 3.5, n).clip(6, 23)        # daytime pattern
            ts = ts.normalize() + pd.to_timedelta(hour_shift, unit="h")
            amt = np.round(np.clip(np.exp(rng.normal(mu, sd, n)), 100, LIMIT - 1), -2)
            if kind in ("cash_in", "cash_out"):
                reg = users.region.to_numpy()[who]
                cp = np.array([rng.choice(agents.agent_id[agents.region == r].to_numpy()) for r in reg]) if n else []
            elif kind == "p2p":
                cp = uid[rng.integers(0, n_users, n)]
            elif kind == "merchant":
                cp = np.array(merchants)[rng.integers(0, len(merchants), n)]
            else:
                cp = np.full(n, "BILLER" if kind == "bill" else "AIRTIME")
            rows.append(pd.DataFrame({"ts": ts, "user_id": uid[who], "type": kind, "amount": amt,
                                      "counterparty": cp, "fraud_pattern": ""}))
    tx = pd.concat(rows, ignore_index=True)

    # ---------------------------------------------------------- fraud injection
    fraud = []
    victims = rng.choice(uid, 60, replace=False)
    for v in victims:                                               # account takeover
        t0 = START + pd.Timedelta(days=int(rng.integers(5, 175)), hours=int(rng.integers(0, 4)))
        for j in range(int(rng.integers(4, 9))):
            fraud.append((t0 + pd.Timedelta(minutes=int(7 * j + rng.integers(0, 6))), v, "p2p",
                          float(np.round(rng.uniform(40_000, 150_000), -3)), f"U{int(rng.integers(n_users)):05d}",
                          "takeover"))
    mules = rng.choice(uid, 25, replace=False)
    for mu_ in mules:                                               # mule accounts
        t0 = START + pd.Timedelta(days=int(rng.integers(5, 170)))
        senders = rng.choice(uid, int(rng.integers(8, 20)), replace=False)
        total = 0.0
        for s in senders:
            a = float(np.round(rng.uniform(15_000, 90_000), -3))
            total += a
            fraud.append((t0 + pd.Timedelta(hours=float(rng.uniform(0, 30))), s, "p2p", a, mu_, "mule_in"))
        for j in range(int(np.ceil(total / 180_000))):
            fraud.append((t0 + pd.Timedelta(hours=31 + j), mu_, "cash_out", float(min(180_000, total - j * 180_000)),
                          rng.choice(agents.agent_id), "mule_out"))
    for s in rng.choice(uid, 20, replace=False):                    # structuring
        t0 = START + pd.Timedelta(days=int(rng.integers(5, 170)), hours=10)
        dest = f"U{int(rng.integers(n_users)):05d}"
        for j in range(int(rng.integers(4, 8))):
            fraud.append((t0 + pd.Timedelta(hours=3 * j), s, "p2p", float(LIMIT - rng.integers(1, 15) * 500), dest,
                          "structuring"))
    fr = pd.DataFrame(fraud, columns=["ts", "user_id", "type", "amount", "counterparty", "fraud_pattern"])
    tx = pd.concat([tx, fr], ignore_index=True).sort_values("ts").reset_index(drop=True)
    tx["fee"] = fee(tx.type.to_numpy(), tx.amount.to_numpy())
    tx.insert(0, "tx_id", [f"T{i:07d}" for i in range(len(tx))])
    tx["is_fraud"] = (tx.fraud_pattern != "").astype(int)

    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    tx.to_parquet(out / "transactions.parquet", index=False)
    users.drop(columns=["tier"]).to_csv(out / "users.csv", index=False)
    agents.to_csv(out / "agents.csv", index=False)
    print(f"{len(tx):,} transactions, {tx.is_fraud.sum()} fraudulent ({tx.is_fraud.mean():.3%}), "
          f"{tx.amount.sum()/1e9:.1f} bn XOF")


if __name__ == "__main__":
    main()
