# Bank Branch & Relationship-Manager Performance Dashboard

**An interactive Streamlit dashboard that tracks 8 KPIs for 12 branches and 60 relationship managers of a West African commercial bank, with a fair peer-based scorecard and the statistical analysis behind it.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20measures-F2C811?logo=powerbi&logoColor=black)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

![Dashboard overview](reports/dashboard_overview.png)

## The business question

The commercial department of a bank needs one place to answer, every month:

* Are branches and relationship managers (RMs) **on target** for deposits, loans, income and new accounts?
* Who is growing - and is the growth **healthy** or bought with bad loans?
* How do we rank RMs **fairly** when a retail RM and a corporate RM manage books 100 times apart?

## The 8 KPIs

| # | KPI | How it is computed |
|---|---|---|
| 1 | Customer deposits | Balance at the end of the period |
| 2 | Loans outstanding | Balance at the end of the period |
| 3 | Net banking income (NBI) | Sum over the period |
| 4 | New accounts | Sum over the period |
| 5 | Active customer rate | Active customers / customers |
| 6 | NPL ratio | Non-performing loans / loans outstanding |
| 7 | Cross-sell ratio | Products held / customers |
| 8 | Target achievement | Average achievement on 4 objectives, each capped at 150% so one outlier can't hide three misses |

Balances are **semi-additive** (read at the last month, never summed over time); flows are summed. The same rules are written once in [`src/kpis.py`](src/kpis.py) and mirrored in DAX in [`powerbi/measures.dax`](powerbi/measures.dax).

## Key findings (full year 2025)

| | |
|---|---|
| Network | 67.6 bn XOF deposits · 55.0 bn XOF loans · **4.39 bn XOF net banking income (+11.7%)** |
| Credit quality | NPL ratio **6.7%**, up 0.4 pts on 2024 |
| Delivery | Target achievement **95%** |

1. **Income is concentrated.** The top 20% of RMs generate **70%** of net banking income - mostly corporate and SME desks. Losing one of them is a material risk; they need retention plans and back-ups.
2. **Experience, not book size, drives credit quality.** NPL falls with time in the job (Spearman ρ = -0.46, p < 0.001), while loan-book size shows no significant link (ρ = +0.18, p = 0.17). New RMs need credit coaching more than smaller books.
3. **Touba buys its growth.** Touba grew its loans **32%** in 2025, the fastest in the network, but its NPL ratio is **12.3%**, nearly double the network. Saint-Louis shows growth without that cost: +20% loans at 1.4% NPL - the practice to copy.
4. **Cross-selling pays.** Among retail RMs, each additional product per customer goes with about **+23,000 XOF** of yearly income per customer.

![Income concentration](reports/01_pareto.svg)
![Experience vs NPL](reports/02_experience_vs_npl.svg)
![Branch growth vs quality](reports/03_branch_growth_vs_npl.svg)
![Cross-sell](reports/04_cross_sell.svg)

## The dashboard

| Tab | What it shows |
|---|---|
| **KPI cards** | The 8 KPIs for any period, region, segment or branch, with the change vs. the same period last year |
| **Overview** | Income vs target, NPL trend, deposits and loans |
| **Branches** | Growth-vs-quality bubble chart, income ranking, full branch table with target progress bars |
| **Relationship managers** | Every RM on delivery vs credit quality, the composite scorecard, a drill-down per RM |
| **Analysis** | Univariate distributions, bivariate and trivariate scatter plots with trend lines, correlation matrix |

![Branches tab](reports/dashboard_branches.png)
![Relationship managers tab](reports/dashboard_managers.png)

### A fair scorecard

The composite score (0-100) ranks each RM **against peers of the same segment** using percentile ranks:
net banking income 30%, NPL ratio 20% (lower is better), deposit growth 15%, cross-sell 15%, loan growth 10%, new accounts 10%. A retail RM is never compared with a corporate RM on raw balances.

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py     # synthetic data -> data/
streamlit run app.py            # opens the dashboard at http://localhost:8501
python src/report.py            # static charts for this README
pytest -q                       # 7 KPI tests
```

```
bank-branch-performance-dashboard/
├── app.py                   Streamlit dashboard
├── src/
│   ├── generate_data.py     synthetic bank network (seeded)
│   ├── kpis.py              single source of truth for the 8 KPIs and the scorecard
│   └── report.py            README charts
├── powerbi/measures.dax     the same KPIs as DAX measures
├── tests/test_kpis.py       hand-computed checks of every KPI rule
├── data/                    branches, managers, 1,440 manager-months
└── reports/                 charts and dashboard screenshots
```

## About the data

**Synthetic**, generated by `src/generate_data.py` (seed 7). Branch locations are real towns in Senegal; the bank, the managers and all figures are invented. The project reproduces the kind of branch and RM performance analysis I carried out during a data & BI internship in banking, without using any real bank data.

---

## 🇫🇷 Résumé en français

**Tableau de bord de performance des agences et des gestionnaires de clientèle d'une banque commerciale (Streamlit).**

Le tableau de bord suit 8 indicateurs (dépôts, crédits, produit net bancaire, ouvertures de comptes, taux de clients actifs, taux de créances en souffrance, taux d'équipement, taux de réalisation des objectifs) pour 12 agences et 60 gestionnaires, avec filtres par période, région, segment et agence. Un score composite classe chaque gestionnaire par rapport aux autres gestionnaires de son segment. Les mêmes mesures sont fournies en DAX pour une version Power BI.

Principaux enseignements : 20 % des gestionnaires réalisent 70 % du PNB ; l'ancienneté, et non la taille du portefeuille, explique la qualité du crédit ; l'agence de Touba croît le plus vite (+32 % de crédits) mais avec un taux de créances en souffrance de 12,3 %.

Données **synthétiques** - aucune donnée bancaire réelle.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
