"""Staple food prices in four WAEMU countries, 2016-2026 (WFP open data).

    python src/download_wfp.py     # once, or to refresh
    python src/analysis.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import vizstyle as vs  # noqa: E402

RAW, OUT_R, OUT_C = ROOT / "data" / "raw", ROOT / "results", ROOT / "reports"
COUNTRIES = {"BFA": "Burkina Faso", "MLI": "Mali", "NER": "Niger", "SEN": "Senegal"}
COMMODITY = {"Millet": "Millet", "Maize (white)": "Maize", "Maize": "Maize", "Maize (local)": "Maize",
             "Sorghum (white)": "Sorghum", "Sorghum": "Sorghum", "Sorghum (local)": "Sorghum",
             "Rice (imported)": "Imported rice"}
SHOW = ["Millet", "Maize", "Imported rice"]
R: dict = {}


def load() -> pd.DataFrame:
    frames = []
    for iso in COUNTRIES:
        d = pd.read_csv(RAW / f"wfp_food_prices_{iso.lower()}.csv", skiprows=[1], parse_dates=["date"])
        d["country"] = COUNTRIES[iso]
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d = d[(d.pricetype == "Retail") & (d.unit == "KG") & d.commodity.isin(COMMODITY) & (d.date >= "2016-01-01")]
    d["item"] = d.commodity.map(COMMODITY)
    d["month"] = d.date.dt.to_period("M").dt.to_timestamp()
    return d


def national(d: pd.DataFrame) -> pd.DataFrame:
    """Median retail price across markets, per country, staple and month (robust to outlier markets)."""
    n = d.groupby(["country", "item", "month"]).agg(price=("price", "median"), markets=("market", "nunique")).reset_index()
    base = n[n.month.dt.year == 2019].groupby(["country", "item"]).price.mean().rename("base_2019")
    n = n.join(base, on=["country", "item"])
    n["index_2019"] = 100 * n.price / n.base_2019
    return n


def summary(n: pd.DataFrame) -> pd.DataFrame:
    last = n.month.max()
    R["latest_month"] = last.strftime("%B %Y")
    rows = []
    for (c, i), g in n.groupby(["country", "item"]):
        g = g.set_index("month").price
        if g.index.max() < last - pd.DateOffset(months=2) or 2019 not in g.index.year:
            continue
        l12 = g[g.index > last - pd.DateOffset(months=12)].mean()
        yoy_m = g.index.max()
        prev = g.get(yoy_m - pd.DateOffset(years=1))
        pk = g.idxmax()
        rows.append({"Country": c, "Staple": i, "Latest month": yoy_m.strftime("%b %Y"), "Price (XOF/kg)": g.iloc[-1],
                     "Change vs 2019": l12 / g[g.index.year == 2019].mean() - 1,
                     "Year-on-year": (g.iloc[-1] / prev - 1) if prev else np.nan,
                     "Peak month": pk.strftime("%b %Y"), "Peak price": g.max()})
    t = pd.DataFrame(rows).set_index(["Country", "Staple"])
    t.to_markdown(OUT_R / "price_summary.md", floatfmt=",.2f")
    return t


def seasonality(n: pd.DataFrame) -> pd.DataFrame:
    """Average seasonal factor: price / centred 12-month moving average, by calendar month (2016-2025)."""
    out = []
    for (c, i), g in n.groupby(["country", "item"]):
        s = g.set_index("month").price.asfreq("MS").interpolate(limit=2)
        ma = s.rolling(12, center=True).mean().rolling(2).mean()
        f = (s / ma).dropna()
        f = f[f.index.year <= 2025]
        out.append(f.groupby(f.index.month).mean().rename("factor").reset_index().assign(country=c, item=i))
    return pd.concat(out).rename(columns={"month": "m"})


def chart_trends(n: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.6), sharex=True, sharey=True)
    colors = dict(zip(SHOW, [vs.BLUE, vs.ORANGE, vs.AQUA]))
    for ax, c in zip(axes.flat, COUNTRIES.values()):
        g = n[n.country == c]
        ax.axhline(100, color=vs.MUTED, lw=0.8)
        for i in SHOW:
            s = g[g.item == i].set_index("month").index_2019
            if len(s):
                ax.plot(s.index, s.rolling(3, min_periods=1).mean(), color=colors[i], lw=1.8)
        ax.set_title(c, fontsize=11)
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    handles = [plt.Line2D([], [], color=colors[i], lw=2) for i in SHOW]
    fig.legend(handles, SHOW, loc="upper left", bbox_to_anchor=(0.01, 0.955), ncol=3, frameon=False)
    fig.suptitle("Staple prices surged in 2022-2024 and are still well above 2019",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", y=1.03)
    fig.text(0.01, 0.985, "Retail price index, 2019 average = 100, national median across markets, 3-month average",
             fontsize=9, color=vs.INK_2)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    vs.source(fig, "Source: WFP VAM food prices via Humanitarian Data Exchange (CC BY-IGO). Analysis: Arnold Zoungrana.")
    vs.save(fig, OUT_C / "01_price_index_by_country.svg")


def chart_season(sf: pd.DataFrame) -> None:
    g = sf[sf["item"] == "Millet"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.axvspan(5.5, 9.5, color="#efefef", lw=0)
    for c, col in zip(COUNTRIES.values(), vs.SERIES):
        s = g[g.country == c].set_index("m").factor
        ax.plot(s.index, s.values - 1, color=col, lw=2, marker="o", ms=4)
    vs.end_labels(ax, 12.25, [(g[(g.country == c) & (g.m == 12)].factor.iloc[0] - 1, c, vs.INK)
                              for c in COUNTRIES.values()], min_gap_frac=0.07)
    ax.axhline(0, color=vs.INK_2, lw=0.8)
    ax.set_xticks(range(1, 13), months)
    ax.set_xlim(0.6, 13.6)
    vs.pct(ax, decimals=0)
    ax.grid(axis="x", visible=False)
    lo, hi = ax.get_ylim()
    ax.text(7.5, hi * 0.92, "lean season (Jun-Sep)", ha="center", fontsize=8.5, color=vs.INK_2)
    ax.set_title("Millet is dearest before the harvest and cheapest just after")
    vs.subtitle(ax, "Average seasonal deviation of the millet price from its 12-month trend, 2016-2025")
    vs.source(fig, "Source: WFP VAM food prices via HDX (CC BY-IGO). Analysis: Arnold Zoungrana.")
    vs.save(fig, OUT_C / "02_millet_seasonality.svg")


def chart_latest(t: pd.DataFrame) -> None:
    d = t.reset_index()
    d = d[d.Staple.isin(SHOW)]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6), sharey=True)
    countries = list(COUNTRIES.values())[::-1]
    for ax, item, col in zip(axes, SHOW, [vs.BLUE, vs.ORANGE, vs.AQUA]):
        g = d[d.Staple == item].set_index("Country").reindex(countries)
        ax.barh(range(len(countries)), g["Change vs 2019"], color=col, height=0.6)
        for k, v in enumerate(g["Change vs 2019"]):
            if pd.notna(v):
                ax.text(v + 0.03, k, f"{v:+.0%}", va="center", fontsize=9)
        ax.set_title(item, fontsize=11)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        vs.pct(ax, "x")
        ax.set_xlim(0, d["Change vs 2019"].max() * 1.3)
    axes[0].set_yticks(range(len(countries)), countries)
    fig.suptitle(f"Last 12 months vs 2019: what a kilo of staple food costs now", x=0.01, ha="left",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    vs.source(fig, f"Average retail price over the 12 months to {R['latest_month']} vs 2019 average. "
                   "Source: WFP VAM via HDX (CC BY-IGO).")
    vs.save(fig, OUT_C / "03_change_vs_2019.svg")


def main() -> None:
    vs.apply()
    OUT_R.mkdir(exist_ok=True)
    OUT_C.mkdir(exist_ok=True)
    d = load()
    R["observations"] = int(len(d))
    R["markets"] = int(d.groupby("country").market.nunique().sum())
    n = national(d)
    n.to_csv(ROOT / "data" / "national_monthly_prices.csv", index=False, float_format="%.2f")
    t = summary(n)
    sf = seasonality(n)
    sf.to_csv(OUT_R / "seasonal_factors.csv", index=False, float_format="%.4f")
    mil = sf[sf["item"] == "Millet"].pivot(index="m", columns="country", values="factor")
    R["millet_season_amplitude"] = {c: float(mil[c].max() / mil[c].min() - 1) for c in mil}
    R["millet_peak_month"] = {c: int(mil[c].idxmax()) for c in mil}
    R["millet_trough_month"] = {c: int(mil[c].idxmin()) for c in mil}
    R["summary"] = {f"{c} | {i}": {k: (v if not isinstance(v, float) else round(v, 4)) for k, v in r.items()}
                    for (c, i), r in t.iterrows()}
    chart_trends(n)
    chart_season(sf)
    chart_latest(t)
    (OUT_R / "results.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")
    print(t.round(3).to_string())
    print({k: v for k, v in R.items() if k != "summary"})


if __name__ == "__main__":
    main()
