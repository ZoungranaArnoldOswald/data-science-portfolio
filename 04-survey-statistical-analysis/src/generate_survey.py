"""Simulate a customer-satisfaction survey of a mobile network operator in Ghana.

n = 900 respondents, 17 Likert items (1 = strongly disagree ... 5 = strongly agree)
in five dimensions, plus overall satisfaction (1-10), likelihood to recommend
(0-10) and intention to switch operator (yes/no).

The data is SYNTHETIC. It is generated from a known model so the analysis can
be checked against the truth:
    * network quality and value for money drive satisfaction most;
    * customer service matters less, the mobile app barely at all;
    * respondents in the Northern region are less satisfied (weaker coverage);
    * men and women do not differ once service experience is accounted for;
    * one item (SER4) is worded negatively and must be reverse-coded;
    * about 2% of answers are missing at random.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

ITEMS = {
    "NET": ["The network is available wherever I need it", "Calls rarely drop",
            "Mobile data is fast enough for my needs", "Coverage is good when I travel"],
    "VAL": ["Bundles are good value for money", "Prices are clear, with no hidden charges",
            "Promotions are worth it"],
    "SER": ["Customer care solves my problems", "Staff in shops are helpful", "Complaints are handled quickly",
            "I often have to call several times for the same problem"],  # negatively worded
    "MOM": ["Mobile money transfers are reliable", "Mobile money fees are fair", "Agents are easy to find"],
    "APP": ["The self-care app is easy to use", "I can buy bundles easily in the app", "The app rarely crashes"],
}
REGIONS = {"Greater Accra": 0.34, "Ashanti": 0.24, "Western": 0.12, "Eastern": 0.11, "Northern": 0.11, "Volta": 0.08}


def likert(latent: np.ndarray, rng, noise=0.75) -> np.ndarray:
    x = 3 + 1.1 * latent + rng.normal(0, noise, latent.shape)
    return np.clip(np.rint(x), 1, 5).astype(int)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=900)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.n

    region = rng.choice(list(REGIONS), n, p=list(REGIONS.values()))
    gender = rng.choice(["Female", "Male"], n, p=[0.48, 0.52])
    age = rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], n, p=[0.24, 0.32, 0.22, 0.13, 0.09])
    occupation = rng.choice(["Student", "Trader", "Salaried", "Self-employed", "Unemployed"], n,
                            p=[0.2, 0.25, 0.27, 0.2, 0.08])
    plan = rng.choice(["Prepaid", "Postpaid"], n, p=[0.86, 0.14])
    tenure = rng.choice(["< 1 year", "1-3 years", "3-5 years", "> 5 years"], n, p=[0.17, 0.33, 0.24, 0.26])

    # latent perceptions (correlated through a general "mood" factor)
    g = rng.normal(0, 0.45, n)
    north = (region == "Northern").astype(float)
    lat = {
        "NET": g + rng.normal(0, 0.8, n) - 0.75 * north + 0.15 * (region == "Greater Accra"),
        "VAL": g + rng.normal(0, 0.8, n) - 0.15 * (occupation == "Student"),
        "SER": g + rng.normal(0, 0.8, n) + 0.2 * (plan == "Postpaid"),
        "MOM": g + rng.normal(0, 0.8, n) - 0.3 * north,
        "APP": g + rng.normal(0, 0.8, n) + 0.25 * np.isin(age, ["18-24", "25-34"]),
    }
    df = pd.DataFrame({"respondent_id": [f"R{i:04d}" for i in range(1, n + 1)], "region": region, "gender": gender,
                       "age_group": age, "occupation": occupation, "plan": plan, "tenure": tenure})
    for dim, texts in ITEMS.items():
        for j in range(len(texts)):
            col = f"{dim}{j + 1}"
            vals = likert(lat[dim], rng)
            df[col] = 6 - vals if col == "SER4" else vals  # negatively worded item
    sat_latent = (0.42 * lat["NET"] + 0.36 * lat["VAL"] + 0.20 * lat["SER"] + 0.12 * lat["MOM"] + 0.03 * lat["APP"]
                  + 0.25 * g + rng.normal(0, 0.55, n))
    df["overall_satisfaction"] = np.clip(np.rint(6.4 + 1.6 * sat_latent), 1, 10).astype(int)
    df["recommend_0_10"] = np.clip(np.rint(6.6 + 2.0 * sat_latent + rng.normal(0, 1.0, n)), 0, 10).astype(int)
    logit = -1.25 - 1.15 * sat_latent - 0.9 * (plan == "Postpaid") + 0.35 * (age == "18-24")
    df["intends_to_switch"] = np.where(rng.random(n) < 1 / (1 + np.exp(-logit)), "Yes", "No")

    # 2% missing at random on items and outcomes
    item_cols = [c for c in df.columns if c[:3] in ITEMS] + ["overall_satisfaction", "recommend_0_10"]
    mask = rng.random((n, len(item_cols))) < 0.02
    df[item_cols] = df[item_cols].astype("Float64").mask(mask)

    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    df.to_csv(out / "survey_responses.csv", index=False)
    codebook = [(f"{d}{j+1}", d, t, "1-5 Likert" + (" (reverse-coded)" if f"{d}{j+1}" == "SER4" else ""))
                for d, ts in ITEMS.items() for j, t in enumerate(ts)]
    codebook += [("overall_satisfaction", "Outcome", "Overall, how satisfied are you with your operator?", "1-10"),
                 ("recommend_0_10", "Outcome", "How likely are you to recommend your operator to a friend?", "0-10"),
                 ("intends_to_switch", "Outcome", "Do you intend to change operator in the next 6 months?", "Yes/No")]
    pd.DataFrame(codebook, columns=["variable", "dimension", "question", "scale"]).to_csv(out / "codebook.csv",
                                                                                        index=False)
    print(f"{n} respondents, {len(item_cols)} scored questions -> data/")


if __name__ == "__main__":
    main()
