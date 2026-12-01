# Customer Satisfaction Survey - Statistical Analysis

**A complete survey analysis for a mobile network operator in Ghana (n = 900): reliability and factor analysis of the questionnaire, group comparisons, regression models and a key-driver analysis - with every result interpreted in plain language.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-OLS%20%7C%20Logit-4051B5)
![SciPy](https://img.shields.io/badge/SciPy-tests-8CAAE6?logo=scipy&logoColor=white)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

## The questions

The operator surveyed 900 customers in six regions. Management wants to know:

1. Does the questionnaire measure what it claims to measure?
2. What drives overall satisfaction, and what makes customers want to **switch operator**?
3. Do satisfaction levels differ between regions, genders and plan types?
4. Where should the next investment go?

## Answers in one minute

* **Network quality and value for money are the two levers.** They have by far the largest effects on satisfaction (standardised β = 0.40 and 0.36, against 0.19 or less for the rest), and each extra point on these 1-5 scales cuts the odds of switching by about **36%**.
* **Both score below average** - they sit in the "fix first" corner of the key-driver chart.
* **The Northern region's lower satisfaction is a network problem.** Northern customers are less satisfied (mean 5.94 vs 6.38 overall), but the gap disappears once network quality is in the model (p = .17). Fixing coverage, not marketing, is the answer there.
* **Postpaid customers are far more loyal**: 13% intend to switch vs 30% of prepaid customers (OR = 0.33 after controls). Migrating heavy prepaid users to postpaid offers is a retention lever.
* **Men and women are equally satisfied** (difference of 0.01 points) - worth reporting, so that no one builds a campaign on an assumed difference.
* **Net Promoter Score is -29** (95% CI -34 to -24), and -46 in the Northern region.

![Key-driver analysis](reports/02_key_drivers.svg)

## Method and results

The full model outputs are in [`results/`](results); the numbers below are read from `results/results.json`, written by the analysis script.

### 1. Data preparation

* 900 respondents, 17 Likert items in five dimensions plus three outcome questions ([codebook](data/codebook.csv)).
* 2.2% of answers are missing at random. Scale scores are computed when at most one item of the scale is missing; models use complete cases.
* **A wording trap.** Item SER4 ("I often have to call several times for the same problem") is negatively worded. Its item-total correlation was **-0.72** and it pushed the Customer service alpha down to **-0.07**. After reverse coding, its item-total correlation is +0.72 and the scale is reliable.

### 2. Reliability and validity

| Scale | Items | Cronbach's α |
|---|---:|---:|
| Network quality | 4 | 0.86 |
| Value for money | 3 | 0.81 |
| Customer service | 4 | 0.86 |
| Mobile money | 3 | 0.83 |
| Self-care app | 3 | 0.83 |

All scales exceed the 0.70 threshold. Exploratory factor analysis (5 factors, varimax rotation, n = 611 complete cases) confirms the structure: KMO = 0.81, Bartlett's χ²(136) = 4332, p < .001, **all 17 items load on their intended factor** (loadings 0.72-0.80, no cross-loading above 0.30), 61% of variance explained. [Loadings table](results/efa_loadings.md).

![Likert items](reports/01_likert_items.svg)

### 3. Group comparisons

| Question | Test | Result | Interpretation |
|---|---|---|---|
| Satisfaction by gender | Welch t-test | t(880) = -0.08, p = .93, Cohen's d = -0.01 | No difference |
| Satisfaction by region | Levene, then Welch ANOVA; Kruskal-Wallis as robustness check | Levene p = .03; F(5, 317) = 3.58, p = .004; H = 15.4, p = .009; η² = 0.018 | Regions differ, but the effect is small |
| Post-hoc | Tukey HSD | Northern < Ashanti (diff = -0.69, p = .003); other pairs n.s. | The gap is concentrated in the North |
| Switching by plan type | χ² test of independence | χ²(1) = 14.1, p < .001, Cramér's V = 0.13 | Prepaid customers are more likely to leave |

![Satisfaction by region](reports/03_satisfaction_by_region.svg)

### 4. What drives satisfaction - OLS regression

Overall satisfaction (1-10) on the five scale scores, controlling for gender, age group, region and plan. Robust (HC3) standard errors. n = 875, R² = 0.57, adjusted R² = 0.56.

| Driver | B | SE | β (standardised) | p |
|---|---:|---:|---:|---:|
| Network quality | 0.64 | 0.04 | **0.40** | < .001 |
| Value for money | 0.57 | 0.04 | **0.36** | < .001 |
| Customer service | 0.30 | 0.04 | 0.19 | < .001 |
| Mobile money | 0.24 | 0.04 | 0.15 | < .001 |
| Self-care app | 0.11 | 0.04 | 0.07 | .002 |

Diagnostics: all VIF < 1.2 (no multicollinearity); Breusch-Pagan p = .61 (no evidence of heteroscedasticity; HC3 errors kept as a safeguard). Full output: [`results/ols_full_summary.txt`](results/ols_full_summary.txt).

**Reading it:** a one-point improvement in perceived network quality (on the 1-5 scale) goes with +0.64 points of overall satisfaction (on the 1-10 scale), all else equal. The app matters statistically but very little in practice.

### 5. What makes customers leave - logistic regression

Intention to switch operator in the next six months (27% say yes). n = 892, McFadden pseudo-R² = 0.10, AUC = 0.72.

![Odds ratios](reports/04_switching_odds_ratios.svg)

| Predictor | Odds ratio | 95% CI | p |
|---|---:|---|---:|
| Network quality (+1 point) | 0.63 | 0.54-0.75 | < .001 |
| Value for money (+1 point) | 0.64 | 0.54-0.76 | < .001 |
| Customer service (+1 point) | 0.82 | 0.69-0.97 | .021 |
| Postpaid plan (vs prepaid) | 0.33 | 0.18-0.58 | < .001 |
| Mobile money, app, age 18-24 | ≈ 1 | include 1 | n.s. |

### 6. Net Promoter Score

| Group | n | NPS | 95% bootstrap CI |
|---|---:|---:|---|
| All respondents | 880 | -28.8 | -33.9 to -23.5 |
| Ashanti (best) | 215 | -18.1 | -28.8 to -7.0 |
| Northern (worst) | 104 | -46.2 | -59.6 to -32.7 |

## Recommendations

1. **Network investment in the Northern region first** - it explains that region's satisfaction gap and is the strongest driver everywhere.
2. **Make value visible**: clearer, better-value bundles ("Bundles are good value for money" is among the three lowest-rated statements).
3. **Retention offer for prepaid customers**, who are 2.3 times more likely to say they will switch.
4. **Do not over-invest in the app** for satisfaction: it is the best-rated dimension and the weakest driver.

## Limitations

* Cross-sectional survey: the models show associations, not causation.
* Intention to switch is self-reported and usually overstates actual churn.
* Variances differ slightly between regions (Levene p = .03); the Welch ANOVA and Kruskal-Wallis test handle this, while the Tukey post-hoc assumes equal variances and should be read as indicative.

## Run it

```bash
pip install -r requirements.txt
python src/generate_survey.py   # synthetic survey -> data/
python src/analysis.py          # tables -> results/, charts -> reports/
pytest -q                       # checks of the statistics and of the conclusions above
```

## About the data

**Synthetic**: generated by `src/generate_survey.py` (seed 2026) from a known model, so every conclusion above can be checked against the truth - the tests do exactly that. Region names are real regions of Ghana; the operator and all answers are invented.

---

## 🇫🇷 Résumé en français

**Analyse statistique complète d'une enquête de satisfaction (opérateur mobile, Ghana, 900 répondants).**

Préparation des données (dont la détection d'un item formulé négativement qu'il fallait inverser), fiabilité des échelles (alpha de Cronbach 0,81 à 0,86), analyse factorielle exploratoire (KMO = 0,81, les 17 items chargent sur le bon facteur), tests de comparaison (t de Welch, ANOVA de Welch, Kruskal-Wallis, Tukey, khi-deux avec V de Cramér), régression linéaire avec erreurs robustes, régression logistique avec odds ratios et Net Promoter Score avec intervalles bootstrap.

Résultats : la qualité du réseau et le rapport qualité-prix sont les deux leviers de la satisfaction et de la fidélité ; l'écart de satisfaction de la région Nord s'explique par la qualité du réseau ; les clients prépayés sont 2,3 fois plus nombreux à vouloir changer d'opérateur. Chaque résultat est interprété en langage simple, avec ses limites.

Données **synthétiques**, générées à partir d'un modèle connu pour pouvoir vérifier les conclusions.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
