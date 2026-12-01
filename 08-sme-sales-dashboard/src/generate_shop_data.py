"""One year of sales for a neighbourhood mini-market in Ouagadougou (SYNTHETIC).

Produces line-level sales (receipt x product), the product catalogue with cost
prices and stock, and customer credit ("carnet") balances - credit sales to
regular customers are common in West African shops and tie up cash.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CATS = {  # category: (n products, price range XOF, margin range)
    "Céréales & farines": (12, (400, 18000), (0.08, 0.14)),
    "Huiles & condiments": (14, (150, 9000), (0.12, 0.22)),
    "Boissons": (18, (250, 1500), (0.18, 0.30)),
    "Produits laitiers": (10, (300, 3500), (0.15, 0.25)),
    "Hygiène & entretien": (16, (200, 4000), (0.20, 0.35)),
    "Conserves & pâtes": (14, (250, 1800), (0.15, 0.25)),
    "Biscuits & confiserie": (12, (50, 1500), (0.25, 0.40)),
    "Crédit téléphone": (4, (500, 5000), (0.04, 0.06)),
}
NAMES = {
    "Céréales & farines": ["Riz parfumé 1kg", "Riz brisé 25kg", "Maïs 1kg", "Mil 1kg", "Farine de blé 1kg", "Sorgho 1kg",
                           "Riz local 5kg", "Fonio 1kg", "Couscous 1kg", "Semoule 1kg", "Flocons d'avoine", "Riz 50kg"],
    "Huiles & condiments": ["Huile 1L", "Huile 5L", "Huile 20L", "Cube bouillon x100", "Sel 1kg", "Tomate concentrée",
                            "Piment en poudre", "Soumbala", "Moutarde", "Mayonnaise", "Vinaigre", "Poivre", "Ail en poudre",
                            "Beurre de karité"],
    "Boissons": ["Eau 1,5L", "Eau 0,5L", "Soda 33cl", "Soda 1,5L", "Jus bissap", "Jus gingembre", "Jus mangue 1L",
                 "Boisson énergisante", "Thé vert", "Café soluble", "Lait chocolaté", "Sirop grenadine", "Eau 10L",
                 "Malt 33cl", "Tonic 33cl", "Jus ananas", "Limonade", "Eau gazeuse"],
    "Produits laitiers": ["Lait en poudre 400g", "Lait concentré", "Yaourt", "Lait UHT 1L", "Fromage portion", "Beurre",
                          "Lait en poudre sachet", "Crème", "Lait caillé", "Lait en poudre 2,5kg"],
    "Hygiène & entretien": ["Savon morceau", "Savon liquide", "Lessive 1kg", "Eau de Javel", "Dentifrice", "Brosse à dents",
                            "Papier toilette", "Couches bébé", "Serviettes hygiéniques", "Shampoing", "Pommade", "Insecticide",
                            "Bougies", "Allumettes", "Éponge", "Déodorant"],
    "Conserves & pâtes": ["Spaghetti 500g", "Macaroni 500g", "Sardines", "Thon", "Corned beef", "Petits pois", "Haricots",
                          "Vermicelle", "Coquillettes", "Maquereau", "Concentré 70g", "Lait de coco", "Pâte d'arachide",
                          "Tomates pelées"],
    "Biscuits & confiserie": ["Biscuits", "Bonbons", "Chocolat", "Chewing-gum", "Gaufrettes", "Croquettes", "Arachides grillées",
                              "Galettes", "Sucre en morceaux", "Sucre 1kg", "Miel", "Confiture"],
    "Crédit téléphone": ["Crédit 500", "Crédit 1000", "Crédit 2000", "Crédit 5000"],
}


def main(seed: int = 3) -> None:
    rng = np.random.default_rng(seed)
    prods = []
    for cat, (n, (lo, hi), (mlo, mhi)) in CATS.items():
        for i in range(n):
            price = float(np.round(np.exp(rng.uniform(np.log(lo), np.log(hi))) / 25) * 25)
            if cat == "Crédit téléphone":
                price = [500, 1000, 2000, 5000][i]
            margin = rng.uniform(mlo, mhi)
            prods.append(dict(product=NAMES[cat][i], category=cat, price=price, cost=round(price * (1 - margin)),
                              popularity=rng.lognormal(0, 1.0) / (price ** 0.35)))
    p = pd.DataFrame(prods)
    p["popularity"] /= p.popularity.sum()

    pnames, pop = p["product"].to_numpy(), p.popularity.to_numpy()
    days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    customers = [f"Client {i:03d}" for i in range(1, 121)]
    rows, rid = [], 0
    for d in days:
        wd = d.dayofweek
        base = 70 * (1.18 if wd in (4, 5) else 0.82 if wd == 6 else 1.0)           # Fri/Sat busy, Sunday quiet
        base *= 1 + 0.10 * (d.month - 1) / 11                                      # growth over the year
        base *= 1.25 if d.day <= 5 or d.day >= 28 else 1.0                         # salary days
        base *= 0.85 if d.month in (3,) else 1.0                                    # Ramadan 2025 (March)
        base *= 1.30 if (d.month == 12 and d.day >= 20) or (d.month == 6 and 3 <= d.day <= 6) else 1.0  # fêtes, Tabaski
        for _ in range(rng.poisson(base)):
            rid += 1
            hour = int(np.clip(rng.choice([8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
                                          p=[.04, .06, .07, .07, .08, .06, .05, .05, .07, .10, .13, .12, .07, .03]), 7, 22))
            ts = d + pd.Timedelta(hours=hour, minutes=int(rng.integers(0, 60)))
            mm_share = 0.18 + 0.22 * (d.dayofyear / 365)                            # mobile money adoption grows
            pay = rng.choice(["Espèces", "Mobile money", "Crédit client"], p=[1 - mm_share - 0.07, mm_share, 0.07])
            cust = rng.choice(customers) if pay == "Crédit client" else ""
            for _ in range(1 + rng.poisson(1.6)):
                k = rng.choice(len(pnames), p=pop)
                q = 1 + rng.poisson(0.6)
                rows.append((f"R{rid:06d}", ts, pnames[k], q, pay, cust))
    s = pd.DataFrame(rows, columns=["receipt", "datetime", "product", "qty", "payment", "customer"])
    s = s.merge(p[["product", "category", "price", "cost"]], on="product")
    s["revenue"] = s.qty * s.price
    s["gross_margin"] = s.qty * (s.price - s.cost)
    # stock on 31 Dec and the credit book
    daily = s[s.datetime >= "2025-12-01"].groupby("product").qty.sum() / 31
    p["avg_daily_sales_dec"] = p["product"].map(daily).fillna(0).round(2)
    p["stock_units"] = np.round(p.avg_daily_sales_dec * rng.uniform(2, 40, len(p))).astype(int)
    credit = s[s.payment == "Crédit client"].groupby("customer").agg(credit_sales=("revenue", "sum"),
                                                                     last_purchase=("datetime", "max"))
    credit["repaid"] = np.round(credit.credit_sales * rng.uniform(0.55, 1.0, len(credit)), -2)
    credit["balance"] = credit.credit_sales - credit.repaid
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    s.to_csv(out / "sales_lines.csv.gz", index=False, compression="gzip")
    p.drop(columns="popularity").to_csv(out / "products.csv", index=False)
    credit.reset_index().to_csv(out / "customer_credit.csv", index=False)
    print(f"{s.receipt.nunique():,} receipts, {len(s):,} lines, revenue {s.revenue.sum()/1e6:.1f} M XOF, "
          f"gross margin {s.gross_margin.sum()/s.revenue.sum():.1%}")


if __name__ == "__main__":
    main()
