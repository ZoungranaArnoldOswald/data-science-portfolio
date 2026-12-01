"""Customer segmentation on real e-commerce data: cleaning, RFM, k-means, out-of-time validation.

    python src/download_data.py     # once
    python src/segmentation.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import vizstyle as vs  # noqa: E402

RAW = ROOT / "data" / "raw" / "online_retail_2010_2011.csv.gz"
OUT_R, OUT_C = ROOT / "results", ROOT / "reports"
SNAPSHOT = pd.Timestamp("2011-09-01")        # segments use the 9 months before; validation the 3 months after
END = pd.Timestamp("2011-12-10")
SRC = "Source: UCI Online Retail II (Chen, 2012), CC BY 4.0 - real transactions of a UK online retailer."
R: dict = {}


# ---------------------------------------------------------------- cleaning
def clean(df: pd.DataFrame) -> pd.DataFrame:
    log = {"raw_rows": len(df)}
    df = df.rename(columns={"Customer ID": "customer", "InvoiceDate": "date", "Price": "price", "Quantity": "qty"})
    df["date"] = pd.to_datetime(df.date)
    df = df[df.customer.notna()]
    log["after_missing_customer"] = len(df)
    df = df[~df.Invoice.astype(str).str.startswith("C")]             # cancellations
    log["after_cancellations"] = len(df)
    df = df[(df.qty > 0) & (df.price > 0)]
    non_product = ["POST", "D", "M", "BANK CHARGES", "DOT", "CRUK", "C2", "PADS", "AMAZONFEE", "B", "S"]
    df = df[~df.StockCode.astype(str).str.upper().isin(non_product)]   # postage, fees, manual adjustments
    log["after_non_products"] = len(df)
    df = df.drop_duplicates()
    log["after_duplicates"] = len(df)
    df["customer"] = df.customer.astype(int)
    df["revenue"] = df.qty * df.price
    R["cleaning"] = log
    return df


# ------------------------------------------------------------- features
def rfm(df: pd.DataFrame, snapshot: pd.Timestamp) -> pd.DataFrame:
    past = df[df.date < snapshot]
    inv = past.groupby(["customer", "Invoice"]).agg(date=("date", "max"), value=("revenue", "sum")).reset_index()
    f = inv.groupby("customer").agg(last=("date", "max"), first=("date", "min"), frequency=("Invoice", "nunique"),
                                    monetary=("value", "sum"), avg_order=("value", "mean"))
    f["recency_days"] = (snapshot - f["last"]).dt.days
    f["tenure_days"] = (snapshot - f["first"]).dt.days
    f["country"] = past.groupby("customer").Country.agg(lambda s: s.mode().iat[0])
    return f.drop(columns=["last", "first"])


def future(df: pd.DataFrame, snapshot: pd.Timestamp) -> pd.DataFrame:
    fut = df[(df.date >= snapshot) & (df.date < END)]
    return fut.groupby("customer").agg(next_revenue=("revenue", "sum"), next_orders=("Invoice", "nunique"))


# ------------------------------------------------------------- clustering
FEATS = ["recency_days", "frequency", "monetary", "avg_order", "tenure_days"]


def transform(f: pd.DataFrame) -> np.ndarray:
    x = f[FEATS].copy()
    for c in ["frequency", "monetary", "avg_order"]:
        x[c] = np.log1p(x[c].clip(upper=x[c].quantile(0.995)))      # heavy tails: winsorise then log
    x["recency_days"] = np.sqrt(x.recency_days)
    return StandardScaler().fit_transform(x)


def choose_k(X: np.ndarray) -> int:
    rows = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=20, random_state=0).fit(X)
        rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(X, km.labels_, sample_size=3000,
                                                                                     random_state=0)})
    t = pd.DataFrame(rows).set_index("k")
    t.to_markdown(OUT_R / "k_selection.md", floatfmt=".3f")
    R["k_selection"] = t.round(3).to_dict(orient="index")
    # business-readable segmentation: best silhouette among k = 4..6
    return int(t.loc[4:6, "silhouette"].idxmax())


def name_segments(p: pd.DataFrame) -> dict:
    """Name clusters from their median profile with explicit, readable rules (robust to label order)."""
    left = list(p.index)
    names = {}
    score = p.monetary.rank() + p.frequency.rank() - p.recency_days.rank()
    champ = score.idxmax(); names[champ] = "Champions"; left.remove(champ)
    lost = p.loc[left, "recency_days"].idxmax(); names[lost] = "Dormant"; left.remove(lost)
    new = p.loc[left, "tenure_days"].idxmin(); names[new] = "New customers"; left.remove(new)
    if left:
        big = p.loc[left, "avg_order"].idxmax(); names[big] = "Big-basket occasionals"; left.remove(big)
    for i, c in enumerate(left):
        names[c] = "Loyal regulars" if i == 0 else f"Regulars {i + 1}"
    return names


# --------------------------------------------------------------- charts
def chart_segments(seg: pd.DataFrame) -> None:
    s = seg.sort_values("revenue_share", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True, gridspec_kw={"width_ratios": [1, 1]})
    y = np.arange(len(s))
    axes[0].barh(y, s.customer_share, color=vs.MUTED, height=0.6)
    axes[1].barh(y, s.revenue_share, color=vs.BLUE, height=0.6)
    for ax, col in [(axes[0], "customer_share"), (axes[1], "revenue_share")]:
        for i, v in enumerate(s[col]):
            ax.text(v + 0.01, i, f"{v:.0%}", va="center", fontsize=9)
        vs.pct(ax, "x")
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        ax.set_xlim(0, max(s.customer_share.max(), s.revenue_share.max()) * 1.2)
    axes[0].set_yticks(y, s.index)
    axes[0].set_title("Share of customers", fontsize=11)
    axes[1].set_title("Share of revenue", fontsize=11)
    fig.suptitle("A small group of customers brings most of the revenue", x=0.01, ha="left", fontsize=13,
                 fontweight="bold")
    fig.tight_layout()
    vs.source(fig, SRC + " Segments built on Dec 2010 - Aug 2011.")
    vs.save(fig, OUT_C / "01_segments_share.svg")


def chart_profiles(seg: pd.DataFrame) -> None:
    cols = [("recency_days", "Days since last order", "{:.0f}"), ("frequency", "Orders", "{:.1f}"),
            ("monetary", "Spend (GBP)", "{:,.0f}"), ("avg_order", "Average order (GBP)", "{:,.0f}")]
    s = seg.sort_values("revenue_share", ascending=False)
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.6), sharey=True)
    y = np.arange(len(s))[::-1]
    for ax, (c, lab, fmt) in zip(axes, cols):
        ax.barh(y, s[c], color=vs.SEQ[4], height=0.6)
        for yy, v in zip(y, s[c]):
            ax.text(v * 1.02 + s[c].max() * 0.01, yy, fmt.format(v), va="center", fontsize=8.5)
        ax.set_title(lab, fontsize=10)
        ax.set_xticks([])
        ax.grid(False)
        ax.spines["bottom"].set_visible(False)
        ax.set_xlim(0, s[c].max() * 1.45)
    axes[0].set_yticks(y, s.index)
    fig.suptitle("Segment profiles (median customer)", x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    vs.source(fig, SRC)
    vs.save(fig, OUT_C / "02_segment_profiles.svg")


def chart_validation(seg: pd.DataFrame) -> None:
    s = seg.sort_values("next_purchase_rate", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True)
    y = np.arange(len(s))
    axes[0].barh(y, s.next_purchase_rate, color=vs.AQUA, height=0.6)
    axes[1].barh(y, s.next_revenue_per_customer, color=vs.AQUA, height=0.6)
    for i, (a, b) in enumerate(zip(s.next_purchase_rate, s.next_revenue_per_customer)):
        axes[0].text(a + 0.01, i, f"{a:.0%}", va="center", fontsize=9)
        axes[1].text(b * 1.02 + 5, i, f"£{b:,.0f}", va="center", fontsize=9)
    axes[0].set_yticks(y, s.index)
    vs.pct(axes[0], "x")
    axes[0].set_xlim(0, 1.1)
    axes[1].set_xlim(0, s.next_revenue_per_customer.max() * 1.25)
    for ax in axes:
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
    axes[0].set_title("Bought again (Sep - Dec 2011)", fontsize=11)
    axes[1].set_title("Revenue per customer, Sep - Dec 2011", fontsize=11)
    fig.suptitle("The segments predict what customers do next", x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    vs.source(fig, SRC + " Out-of-time check: segments fixed on 1 Sep 2011.")
    vs.save(fig, OUT_C / "03_out_of_time_validation.svg")


def main() -> None:
    vs.apply()
    OUT_R.mkdir(exist_ok=True)
    OUT_C.mkdir(exist_ok=True)
    df = clean(pd.read_csv(RAW, dtype={"Invoice": str, "StockCode": str}))
    f = rfm(df, SNAPSHOT)
    X = transform(f)
    k = choose_k(X)
    km = KMeans(n_clusters=k, n_init=50, random_state=0).fit(X)
    f["cluster"] = km.labels_
    prof = f.groupby("cluster")[FEATS].median()
    names = name_segments(prof)
    f["segment"] = f.cluster.map(names)
    f = f.join(future(df, SNAPSHOT)).fillna({"next_revenue": 0, "next_orders": 0})
    seg = f.groupby("segment").agg(customers=("frequency", "size"), revenue=("monetary", "sum"),
                                   recency_days=("recency_days", "median"), frequency=("frequency", "median"),
                                   monetary=("monetary", "median"), avg_order=("avg_order", "median"),
                                   tenure_days=("tenure_days", "median"),
                                   next_purchase_rate=("next_orders", lambda s: (s > 0).mean()),
                                   next_revenue_per_customer=("next_revenue", "mean"))
    seg["customer_share"] = seg.customers / seg.customers.sum()
    seg["revenue_share"] = seg.revenue / seg.revenue.sum()
    seg = seg.sort_values("revenue_share", ascending=False)
    seg.to_markdown(OUT_R / "segments.md", floatfmt=",.2f")
    f.reset_index()[["customer", "country", *FEATS, "segment", "next_revenue", "next_orders"]].to_csv(
        ROOT / "data" / "customer_segments.csv", index=False, float_format="%.2f")
    R.update(k=k, customers=len(f), segments=seg.round(4).to_dict(orient="index"),
             transactions_clean=len(df), period=f"{df.date.min():%d %b %Y} - {df.date.max():%d %b %Y}")
    chart_segments(seg)
    chart_profiles(seg)
    chart_validation(seg)
    (OUT_R / "results.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")
    print(json.dumps(R["cleaning"], indent=1))
    print(pd.DataFrame(R["k_selection"]).T)
    print(seg.round(3).to_string())


if __name__ == "__main__":
    main()
