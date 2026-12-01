"""Aggregate the shop data into compact JSON and inject it into the dashboard template.

    python src/build_dashboard.py      ->  dashboard/index.html (one self-contained file)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def build() -> Path:
    s = pd.read_csv(ROOT / "data" / "sales_lines.csv.gz", parse_dates=["datetime"])
    p = pd.read_csv(ROOT / "data" / "products.csv")
    c = pd.read_csv(ROOT / "data" / "customer_credit.csv", parse_dates=["last_purchase"])
    cats = sorted(s.category.unique())
    pays = ["Espèces", "Mobile money", "Crédit client"]
    s["m"] = s.datetime.dt.month - 1
    s["ci"] = s.category.map({k: i for i, k in enumerate(cats)})
    s["pi"] = s.payment.map({k: i for i, k in enumerate(pays)})

    cube = s.groupby(["m", "ci", "pi"]).agg(r=("revenue", "sum"), g=("gross_margin", "sum")).reset_index()
    receipts = s.drop_duplicates("receipt").groupby(["m", "pi"]).size().rename("n").reset_index()
    heat = (s.assign(w=s.datetime.dt.dayofweek, h=s.datetime.dt.hour)
             .groupby(["m", "w", "h"]).revenue.sum().reset_index())
    prod = s.groupby(["product", "m"]).agg(r=("revenue", "sum"), g=("gross_margin", "sum")).reset_index()
    pidx = {k: i for i, k in enumerate(p["product"])}
    stock = p.assign(cover=np.where(p.avg_daily_sales_dec > 0, p.stock_units / p.avg_daily_sales_dec, 999))
    ref = pd.Timestamp("2025-12-31")
    credit = c.assign(days=(ref - c.last_purchase.dt.normalize()).dt.days).sort_values("balance", ascending=False)

    data = {
        "shop": "Supérette Laafi - Ouagadougou",
        "year": 2025,
        "cats": cats, "pays": pays,
        "cube": cube[["m", "ci", "pi", "r", "g"]].round(0).astype(int).values.tolist(),
        "receipts": receipts.values.tolist(),
        "heat": heat.round(0).astype(int).values.tolist(),
        "products": [[r["product"], cats.index(r.category)] for _, r in p.iterrows()],
        "prod": [[pidx[r["product"]], int(r.m), int(r.r), int(r.g)] for _, r in prod.iterrows()],
        "stock": [[r["product"], r.category, int(r.stock_units), float(r.avg_daily_sales_dec), round(float(r.cover), 1)]
                  for _, r in stock.iterrows()],
        "credit": [[r.customer, int(r.credit_sales), int(r.repaid), int(r.balance), int(r.days)]
                   for _, r in credit.iterrows()],
    }
    tpl = (ROOT / "dashboard" / "template.html").read_text(encoding="utf-8")
    out = ROOT / "dashboard" / "index.html"
    out.write_text(tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":"))),
                   encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size/1024:.0f} KB")
    return out


if __name__ == "__main__":
    build()
