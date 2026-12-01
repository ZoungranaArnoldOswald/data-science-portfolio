# Mobile Money Analytics: Growth, Retention and Fraud Detection

**Analysis of 520,000 mobile-money transactions (6 months, 15,000 users, 320 agents) for a West African operator: what is growing, who stays, and how to catch fraud with a fixed investigation budget.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-time%20windows-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-isolation%20forest-F7931E?logo=scikitlearn&logoColor=white)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

## Questions

1. Which uses of mobile money are growing, and how much fee revenue do they bring?
2. Do new users stay?
3. With investigators able to review only **0.5% of outgoing transactions**, which ones should they look at?
4. Which agents run out of cash?

## Key findings (January - June 2025)

| | January | June |
|---|---:|---:|
| Active users | 6,928 | 8,268 (+19%) |
| Transactions per active user | 9.9 | 12.6 |
| Value transacted | 0.99 bn XOF | 1.42 bn XOF (+44%) |

* **Merchant payments more than doubled (+119%)** while every other use grew 39-44%. Paying in shops is the growth engine; merchant acquisition and QR acceptance deserve the investment. Fee revenue was 25.8 M XOF over the half-year, almost all from cash-out and transfers - merchant payments are free today, a pricing question to study.
* **Retention is the weak spot**: 82% of new users transact again the next month, but only 55% are still active three months later. An onboarding journey for the first 90 days (first bill payment, first merchant payment) is the obvious lever.
* **Fraud**: with 913 alerts over six months (about 5 a day), the alert strategy below flags **71% of fraudulent transactions with 72% precision** - seven alerts in ten are real fraud, against a base rate of 0.5%. It catches 74 M of the 91 M XOF of fraudulent value.
* **Agent liquidity**: 14 of 320 agents ran short of cash on at least one day; all four most exposed agents hold less than 250,000 XOF of float. Raising their float is cheaper than lost transactions.

![Growth by type](reports/01_growth_by_type.svg)
![Cohort retention](reports/02_cohort_retention.svg)

## Fraud detection with a fixed alert budget

Three typical mobile-money fraud patterns are present in the data (and labelled, so detection can be measured):

| Pattern | What it looks like |
|---|---|
| **Account takeover** | A hijacked account sends a burst of large transfers to new recipients, at night |
| **Money mules** | An account receives money from many unrelated people (scam victims), then cashes out fast |
| **Structuring** | Repeated transfers just under the 200,000 XOF limit |

**Features**, computed only from information available at the time of each transaction: amount compared with the user's own history, hour, number of transfers in the last hour, first transfer to this recipient, amount near the limit, number of distinct senders to the account in the last two days (for cash-outs) and to the recipient (for transfers).

**Three alerting strategies**, each allowed the same 913 alerts:

| Strategy | Precision | Recall | Takeover | Payments to mules | Mule cash-out | Structuring |
|---|---:|---:|---:|---:|---:|---:|
| Isolation forest (unsupervised) | 45% | 44% | 74% | 5% | 51% | 76% |
| Rules (documented typologies) | 71% | 70% | 66% | 55% | 100% | 100% |
| **Rules + anomaly safety net** | **72%** | **71%** | 67% | 56% | 100% | 100% |

![Fraud recall](reports/03_fraud_recall_by_pattern.svg)

**Reading it.** Readable rules built on known typologies do most of the work and every alert can be explained to the investigator ("4 transfers in the last hour, at 1 a.m., to new recipients"). The unsupervised model is weaker on its own but is the better detector of takeovers, the pattern rules describe least well. Reserving 10% of the alert budget for the most anomalous transactions the rules did not flag gives the best result and keeps a door open to fraud nobody has written a rule for yet. A sample of the alert list is in [`results/top_alerts_sample.csv`](results/top_alerts_sample.csv).

*Caveat*: the fraud patterns are simulated, so the rules match them better than they would match real, evolving fraud. In production the rule thresholds are tuned on investigated cases and the precision is monitored every month.

## Run it

```bash
pip install -r requirements.txt
python src/generate_transactions.py   # about 1 minute -> data/transactions.parquet
python src/analysis.py                # KPIs, retention, fraud detection, agents, charts
pytest -q
```

```
mobile-money-analytics/
├── src/
│   ├── generate_transactions.py   users, agents, merchants, 6 months of transactions, injected fraud
│   └── analysis.py                KPIs, cohorts, fraud features and alerting, agent liquidity
├── data/                          users, agents, a 500-row sample (full file is regenerated)
├── results/                       monthly KPIs, fraud scores, alert sample, agents at risk
└── reports/                       charts
```

## About the data

**Synthetic**: `src/generate_transactions.py` (seed 9). Region names are real places in Côte d'Ivoire; the operator, users, agents and every transaction are invented. The full transaction file (10 MB) is not stored in the repository; it is regenerated in about a minute.

---

## 🇫🇷 Résumé en français

**Analyse de 520 000 transactions mobile money (6 mois, 15 000 utilisateurs, 320 agents).**

Le paiement marchand a plus que doublé (+119 %) alors que les autres usages progressent de 39 à 44 % ; 82 % des nouveaux utilisateurs reviennent le mois suivant mais seulement 55 % sont encore actifs trois mois plus tard. Pour la fraude (piratage de compte, comptes « mules », fractionnement sous le plafond), une stratégie d'alertes combinant des règles lisibles et un modèle de détection d'anomalies signale 71 % des transactions frauduleuses avec 72 % de précision, en ne demandant aux enquêteurs que 5 alertes par jour. Enfin, l'analyse de liquidité identifie les agents qui manquent d'espèces.

Données **synthétiques**.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
