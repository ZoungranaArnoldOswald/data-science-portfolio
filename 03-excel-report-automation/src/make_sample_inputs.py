"""Create realistic, messy monthly sales exports for six depots of a distributor.

Every depot exports its sales differently - this is the real-world mess the
report automation has to absorb:

    YOP  CSV ';'   decimal comma, dd/mm/yyyy, "1 250 000" amounts
    TRE  XLSX      two title rows above the header, real Excel dates, UPPERCASE headers
    BKE  CSV ','   ISO dates, prices written "4 500 FCFA", upper-case product names with typos
    YAM  XLSX      dates as French text ("5 mars 2025"), trailing spaces, rows exported twice
    SPE  CSV ';'   a "Type" column with returns (RETOUR), some unit prices missing
    KHG  CSV ';'   latin-1 encoding, quantities like "12,0"

Besides the messy inputs it writes `truth/clean_transactions.csv`, the data the
cleaning pipeline is expected to recover. The tests compare the two.

All data is SYNTHETIC (company, clients, figures). Depot towns are real places in Côte d'Ivoire.
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT, TRUTH = ROOT / "input", ROOT / "truth"

DEPOTS = {"YOP": ("Abidjan Yopougon", "Abidjan"), "TRE": ("Abidjan Treichville", "Abidjan"),
          "BKE": ("Bouake", "Centre"), "YAM": ("Yamoussoukro", "Centre"),
          "SPE": ("San-Pedro", "Sud-Ouest"), "KHG": ("Korhogo", "Nord")}
CATALOGUE = [  # product, category, unit price (XOF)
    ("Eau minerale 1,5L x6", "Boissons", 2_400), ("Soda cola 33cl x24", "Boissons", 9_600),
    ("Soda orange 33cl x24", "Boissons", 9_600), ("Jus d'ananas 1L x12", "Boissons", 13_200),
    ("Biere blonde 65cl x12", "Boissons", 7_800), ("Malt sans alcool 33cl x24", "Boissons", 10_800),
    ("Riz parfume 25kg", "Epicerie", 17_500), ("Huile vegetale 5L", "Epicerie", 6_900),
    ("Sucre en poudre 1kg x10", "Epicerie", 7_000), ("Farine de ble 50kg", "Epicerie", 24_000),
    ("Lait concentre sucre x48", "Epicerie", 19_200), ("Tomate concentree 400g x24", "Epicerie", 12_000),
    ("Spaghetti 500g x20", "Epicerie", 8_000), ("Cafe soluble 200g x12", "Epicerie", 21_600),
    ("Savon de menage x72", "Hygiene", 14_400), ("Lessive 1kg x10", "Hygiene", 9_500),
]
CHANNELS = ["Boutique", "Supermarche", "Maquis", "Hotel", "Grossiste"]
MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre",
        "novembre", "decembre"]


def fr_amount(x: float) -> str:
    """1250000 -> '1 250 000' with a non-breaking space, as French Excel exports do."""
    return f"{x:,.0f}".replace(",", " ")


def typo(rng, s: str) -> str:
    s = s.upper()
    i = int(rng.integers(1, len(s) - 1))
    return s[:i] + s[i + 1:] if rng.random() < 0.5 else s.replace(" ", "  ", 1)


def transactions(rng, months: list[str]) -> pd.DataFrame:
    weight = {"YOP": 1.5, "TRE": 1.3, "BKE": 1.0, "YAM": 0.8, "SPE": 0.9, "KHG": 0.6}
    clients = {d: [(f"{d}-C{i:03d}", rng.choice(CHANNELS, p=[0.45, 0.12, 0.2, 0.08, 0.15])) for i in range(60)]
               for d in DEPOTS}
    rows = []
    for mi, m in enumerate(months):
        y, mo = map(int, m.split("-"))
        first = date(y, mo, 1)
        ndays = ((first.replace(month=mo % 12 + 1, year=y + (mo == 12))) - first).days
        for d, w in weight.items():
            # Korhogo slips in March (late truck deliveries) - something for the report to show
            factor = w * (1 + 0.05 * mi) * (0.72 if (d == "KHG" and mo == 3) else 1.0)
            for _ in range(int(rng.poisson(230 * factor))):
                cid, ch = clients[d][int(rng.integers(0, 60))]
                p, cat, price = CATALOGUE[int(rng.integers(0, len(CATALOGUE)))]
                qty = int(rng.integers(1, 6) * (8 if ch == "Grossiste" else 3 if ch == "Supermarche" else 1))
                kind = "VENTE"
                if rng.random() < 0.025:
                    qty, kind = -max(1, qty // 2), "RETOUR"
                rows.append(dict(date=first + timedelta(days=int(rng.integers(0, ndays))), depot=d,
                                 client=cid, canal=ch, produit=p, categorie=cat, quantite=qty,
                                 prix_unitaire=price, type=kind))
    df = pd.DataFrame(rows).drop_duplicates(["date", "depot", "client", "produit", "quantite"])
    df = df.sort_values(["depot", "date"]).reset_index(drop=True)
    df["montant"] = df.quantite * df.prix_unitaire
    return df


def write_depot(rng, d: str, df: pd.DataFrame, month: str, log: list) -> None:
    out = INPUT / month
    out.mkdir(parents=True, exist_ok=True)
    g = df[df.depot == d].copy()
    if d == "YOP":
        t = pd.DataFrame({"Date": g.date.map(lambda x: x.strftime("%d/%m/%Y")), "Client": g.client, "Canal": g.canal,
                          "Article": g.produit, "Qté": g.quantite, "PU": g.prix_unitaire.map(fr_amount),
                          "Montant": g.montant.map(fr_amount)})
        t.to_csv(out / f"ventes_YOP_{month}.csv", sep=";", index=False, encoding="utf-8")
    elif d == "TRE":
        path = out / f"VENTES TREICHVILLE {month}.xlsx"
        t = pd.DataFrame({"DATE VENTE": pd.to_datetime(g.date), "CODE CLIENT": g.client, "CANAL": g.canal,
                          "PRODUIT": g.produit, "QUANTITE": g.quantite, "PRIX UNITAIRE": g.prix_unitaire})
        with pd.ExcelWriter(path, engine="openpyxl") as xw:
            t.to_excel(xw, index=False, startrow=2)
            xw.sheets["Sheet1"]["A1"] = f"DEPOT TREICHVILLE - EXTRACTION DES VENTES {month}"
    elif d == "BKE":
        names = [typo(rng, p) if rng.random() < 0.3 else p.upper() for p in g.produit]
        t = pd.DataFrame({"date": g.date.map(lambda x: x.isoformat()), "client_id": g.client, "channel": g.canal,
                          "product": names, "qty": g.quantite, "unit_price": g.prix_unitaire.map(lambda x: f"{fr_amount(x)} FCFA")})
        # two lines for a product the catalogue does not know -> must be rejected, not guessed
        bad = t.iloc[:2].copy()
        bad["product"] = ["PRODUIT ESSAI PROMO", "ECHANTILLON GRATUIT"]
        t = pd.concat([t, bad], ignore_index=True)
        log.append(("BKE", month, "unknown_product", 2))
        t.to_csv(out / f"bke_sales_{month.replace('-', '')}.csv", index=False, encoding="utf-8")
    elif d == "YAM":
        t = pd.DataFrame({"Date de vente": g.date.map(lambda x: f"{x.day} {MOIS[x.month - 1]} {x.year}"),
                          "Client ": g.client + "  ", "Canal": g.canal, "Désignation": g.produit + " ",
                          "Quantité": g.quantite, "Prix": g.prix_unitaire})
        dup = t.sample(frac=0.04, random_state=int(rng.integers(1e9)))
        log.append(("YAM", month, "duplicate", len(dup)))
        pd.concat([t, dup]).to_excel(out / f"Yamoussoukro_{month}.xlsx", index=False)
    elif d == "SPE":
        price = g.prix_unitaire.astype("object")
        miss = rng.random(len(g)) < 0.03
        price[miss] = ""
        log.append(("SPE", month, "missing_price", int(miss.sum())))
        t = pd.DataFrame({"Date": g.date.map(lambda x: x.strftime("%d/%m/%Y")), "Type": g.type, "Client": g.client,
                          "Canal": g.canal, "Produit": g.produit, "Quantite": g.quantite.abs(), "PU": price})
        t.to_csv(out / f"SPE_{month}.csv", sep=";", index=False, encoding="utf-8")
    elif d == "KHG":
        t = pd.DataFrame({"Date": g.date.map(lambda x: x.strftime("%d/%m/%Y")), "Client": g.client, "Canal": g.canal,
                          "Désignation article": g.produit, "Quantité": g.quantite.map(lambda q: f"{q},0"),
                          "Prix unitaire": g.prix_unitaire})
        t.to_csv(out / f"korhogo_{month}.csv", sep=";", index=False, encoding="latin-1")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    months = ["2025-01", "2025-02", "2025-03"]
    df = transactions(rng, months)
    log: list = []
    for m in months:
        dm = df[df.date.map(lambda x: x.strftime("%Y-%m")) == m]
        for d in DEPOTS:
            write_depot(rng, d, dm, m, log)
    TRUTH.mkdir(exist_ok=True)
    df.to_csv(TRUTH / "clean_transactions.csv", index=False)
    pd.DataFrame(log, columns=["depot", "month", "issue", "rows"]).to_csv(TRUTH / "injected_issues.csv", index=False)
    # targets set by head office
    actual = df.assign(m=df.date.map(lambda x: x.strftime("%Y-%m"))).groupby(["depot", "m"]).montant.sum()
    tgt = (actual.groupby("depot").transform("mean") * 1.08).round(-5).reset_index()
    tgt.columns = ["depot", "mois", "objectif_ca"]
    tgt.to_csv(INPUT / "objectifs_2025.csv", index=False)
    pd.DataFrame(CATALOGUE, columns=["produit", "categorie", "prix_catalogue"]).to_csv(INPUT / "catalogue.csv", index=False)
    pd.DataFrame([(k, *v) for k, v in DEPOTS.items()], columns=["depot", "nom_depot", "region"]).to_csv(
        INPUT / "depots.csv", index=False)
    print(f"{len(df):,} clean transactions -> {sum(1 for _ in INPUT.rglob('*.*'))} messy input files")


if __name__ == "__main__":
    main()
