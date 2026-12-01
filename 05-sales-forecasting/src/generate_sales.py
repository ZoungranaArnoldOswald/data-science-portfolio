"""Weekly sales of a beverage distributor in Senegal, 2021-2025 (SYNTHETIC).

Demand is built from components a forecaster must handle:
    trend          +7% a year
    hot season     peak March-May, dip in the rainy season (July-September)
    Ramadan        -18% on soft drinks during the fasting weeks... then a rebound for Korité (Eid al-Fitr)
    Tabaski        +25% the week before Eid al-Adha
    year-end       +12% in the last two weeks of December
    promotions     planned promotions lift volume ~15%
    noise          ~6% random variation

Ramadan and Tabaski move about 11 days earlier every year, which is exactly
what defeats a plain "same week last year" forecast.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# First and last day of Ramadan, and Tabaski (Eid al-Adha) - approximate civil dates for Senegal
RAMADAN = {2021: ("2021-04-13", "2021-05-12"), 2022: ("2022-04-02", "2022-05-01"), 2023: ("2023-03-23", "2023-04-20"),
           2024: ("2024-03-11", "2024-04-09"), 2025: ("2025-03-01", "2025-03-30"), 2026: ("2026-02-18", "2026-03-19")}
TABASKI = {2021: "2021-07-21", 2022: "2022-07-10", 2023: "2023-06-29", 2024: "2024-06-17", 2025: "2025-06-07",
           2026: "2026-05-27"}


def calendar(start: str, end: str) -> pd.DataFrame:
    """Weekly calendar (weeks ending Sunday) with every event flag the models may use."""
    weeks = pd.date_range(start, end, freq="W-SUN")
    df = pd.DataFrame({"week": weeks})
    wstart = df.week - pd.Timedelta(days=6)
    ram = np.zeros(len(df))
    korite = np.zeros(len(df), dtype=int)
    tab = np.zeros(len(df), dtype=int)
    for y, (a, b) in RAMADAN.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        overlap = (np.minimum(df.week, b) - np.maximum(wstart, a)).dt.days + 1
        ram = np.maximum(ram, np.clip(overlap, 0, 7) / 7)            # share of the week in Ramadan
        korite |= ((wstart <= b + pd.Timedelta(days=1)) & (df.week >= b + pd.Timedelta(days=1))).to_numpy()
    for y, t in TABASKI.items():
        t = pd.Timestamp(t)
        tab |= ((df.week >= t - pd.Timedelta(days=7)) & (df.week < t)).to_numpy()
    df["ramadan_share"] = ram.round(3)
    df["korite_week"] = korite.astype(int)
    df["tabaski_week"] = tab.astype(int)
    df["year_end"] = ((df.week.dt.month == 12) & (df.week.dt.day >= 18)).astype(int)
    return df


def main() -> None:
    rng = np.random.default_rng(21)
    cal = calendar("2021-01-03", "2025-12-28")
    t = np.arange(len(cal)) / 52
    doy = cal.week.dt.dayofyear.to_numpy() / 365.25
    season = 1 + 0.16 * np.cos(2 * np.pi * (doy - 0.33)) - 0.07 * np.cos(4 * np.pi * (doy - 0.6))
    promo = np.zeros(len(cal), dtype=int)
    for y in range(2021, 2026):  # ~6 planned promotion weeks a year, avoiding Ramadan
        weeks = np.where((cal.week.dt.year == y) & (cal.ramadan_share == 0))[0]
        promo[rng.choice(weeks, 6, replace=False)] = 1
    cal["promotion"] = promo
    level = 42_000 * (1.07 ** t) * season
    level *= 1 - 0.18 * cal.ramadan_share + 0.22 * cal.korite_week + 0.25 * cal.tabaski_week + 0.12 * cal.year_end
    level *= 1 + 0.15 * cal.promotion
    cal["cases_sold"] = np.round(level * rng.lognormal(0, 0.06, len(cal))).astype(int)
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    cal.to_csv(out / "weekly_sales.csv", index=False)
    # the future calendar (known in advance: holidays and the promotion plan) for the forecast period
    fut = calendar("2026-01-04", "2026-03-29")
    fut["promotion"] = 0
    fut.loc[fut.week == pd.Timestamp("2026-01-25"), "promotion"] = 1
    fut.to_csv(out / "future_calendar.csv", index=False)
    print(f"{len(cal)} weeks of history, {len(fut)} future weeks -> data/")


if __name__ == "__main__":
    main()
