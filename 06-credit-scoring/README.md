# Explainable Credit Scoring for Microfinance

**A points-based credit scorecard (Weight of Evidence + logistic regression) for a West African microfinance institution, benchmarked against gradient boosting, validated out of time, tested for gender fairness, and turned into a profit-maximising approval rule.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-logistic%20regression-4051B5)
![scikit-learn](https://img.shields.io/badge/scikit--learn-gradient%20boosting-F7931E?logo=scikitlearn&logoColor=white)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

## The business question

Loan officers approve micro-loans on judgement. The institution wants a score that:

* **predicts default** (90+ days late within 12 months) better than judgement alone;
* is **fully explainable** - a client who is declined must be told why, and a credit committee or the supervisor must be able to read the model on one page;
* can use **mobile-money statements** (shared with the client's consent) to score clients who have no credit history;
* is **fair** - it must not penalise women, who are 60% of the clients.

## Results

Trained on 6,003 loans from 2023-2024, tested on 2,997 loans from **2025 that the model never saw** (out-of-time validation).

| Model (2025 loans) | AUC | Gini | KS |
|---|---:|---:|---:|
| **Scorecard** (7 characteristics, points table) | **0.735** | 0.471 | 0.377 |
| Gradient boosting (all 17 characteristics) | 0.748 | 0.496 | 0.396 |

* **The transparent scorecard is almost as accurate as the black box.** The gap in AUC (0.013) is not statistically significant (bootstrap 95% CI: -0.010 to +0.036). For a credit decision that must be explained, the scorecard wins.
* **Mobile-money data adds real predictive power**: AUC 0.707 → 0.735. Inflow volatility and months of activity rank 3rd and 4th by information value, just behind repayment history and debt-service ratio. Clients who do not share a statement are not rewarded for it (82 points, slightly below average).
* **A profit-based cut-off at 554 points** approves 80% of applicants, lowers the default rate of approved loans from 7.5% to **4.6%**, and raises net profit on the 2025 portfolio **from 113 M to 137 M XOF (+22%)** under the stated margin and loss assumptions.
* **Fair by design and by audit**: gender is not an input, and at the cut-off women and men are approved at the same rate (80.0% vs 80.0%).
* **Watch-point**: 2025 defaults (7.5%) ran above the training period (5.8%). The score still ranks borrowers well, but its probabilities need recalibration - exactly what a monitoring routine should catch.

![Information value](reports/01_information_value.svg)
![Score distribution](reports/02_score_distribution.svg)
![Profit by cut-off](reports/03_profit_by_cutoff.svg)
![Mobile money uplift](reports/04_mobile_money_uplift.svg)

## The scorecard

Each characteristic adds points; the total gives the score. 600 points = odds of 50 good loans to 1 bad, and every **+20 points doubles the odds** of repayment. Extract (full table in [`results/scorecard_points.md`](results/scorecard_points.md)):

| Characteristic | Attribute | Default rate | Points |
|---|---|---:|---:|
| Max days late on previous loan | 5 days or less | 4.3% | 91 |
| | 6-20 days | 9.3% | 65 |
| | more than 20 days | 14.0% | 51 |
| | first loan (no history) | 5.5% | 83 |
| Debt-service ratio (instalments / revenue) | up to 16% | 4.2% | 92 |
| | above 36% | 11.0% | 60 |
| Mobile-money inflow volatility | lowest (≤ 0.19) | 3.7% | 96 |
| | highest (> 0.71) | 11.2% | 59 |
| | statement not shared | 5.7% | 82 |
| Mobile-money months active | more than 40 | 2.9% | 104 |
| | 13 or fewer | 8.8% | 67 |

**Every decline comes with reasons.** The three characteristics that cost the applicant the most points are returned as reason codes, for example:

> Application A06016 - declined: *previous loan more than 20 days late (-40 pts); mobile-money account active 13-24 months only (-27 pts); fees charged in more than one month (-21 pts).*

## Method

1. **Features** from the application: revenue, debt-service ratio, loan-to-revenue, years in business, sector, region, loan cycle, previous repayment, guarantor, group loan, plus four mobile-money indicators.
2. **Binning** of each numeric variable into quantile bins, merged until the default rate moves in one direction only (monotonic WoE), with a separate bin for missing values (no credit history, no mobile-money statement).
3. **Selection** by information value (IV ≥ 0.02), then by coefficient sign and significance in the logistic regression.
4. **Scaling** to points (PDO = 20, 600 points at 50:1 odds).
5. **Validation** out of time; challenger model (gradient boosting) on the same split; bootstrap confidence interval for the AUC difference.
6. **Decision**: cut-off chosen on expected profit (9% net margin on a repaid loan, 55% loss on a defaulted one), then a fairness audit at that cut-off.

## Limitations

* The data only contains **approved** loans: the score has never seen the applicants who were refused (reject inference is the next step).
* Margin and loss assumptions drive the cut-off; they should come from the institution's finance team.
* Use of mobile-money data requires the client's explicit consent and compliance with data-protection rules.

## Run it

```bash
pip install -r requirements.txt
python src/generate_applications.py   # synthetic loan book -> data/
python src/scorecard.py               # scorecard, challenger, cut-off, fairness, charts
pytest -q
```

## About the data

**Synthetic**: `src/generate_applications.py` (seed 5) creates 9,000 loans from a known risk model, so the scorecard can be checked against the truth (the best achievable AUC on this data is about 0.76). No real client data is used.

---

## 🇫🇷 Résumé en français

**Score de crédit explicable pour une institution de microfinance.**

Grille de score par points (Weight of Evidence + régression logistique) construite sur les prêts 2023-2024 et validée sur les prêts 2025 jamais vus par le modèle : AUC 0,735, presque autant qu'un modèle de gradient boosting (0,748, écart non significatif), mais entièrement lisible et avec des motifs de refus pour chaque client. Les données de mobile money (avec consentement) améliorent nettement la prédiction. Le seuil d'acceptation est choisi sur la rentabilité : 80 % d'acceptation, taux de défaut des prêts accordés ramené de 7,5 % à 4,6 %, bénéfice +22 %. Le genre n'est pas utilisé et le taux d'acceptation est identique pour les femmes et les hommes.

Données **synthétiques**.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
