# Arnold Zoungrana · Data Analytics & BI Portfolio

**Data analyst and BI developer from Burkina Faso, working on West African data: banking, microfinance, mobile money, retail and food markets.**

* BSc in Statistics and Business Intelligence - **First-Class Honours** (Dakar, 2025)
* **MSc in Big Data Analytics**, University of Ghana (in progress)
* Internships: data & BI in a commercial bank (branch and relationship-manager performance analysis) and management control in a bank (reporting automation)

`Python` `SQL` `Power BI / DAX` `Excel` `Streamlit` `statistics` `machine learning` `data warehousing`

> 🇫🇷 Portfolio de projets data en Afrique de l'Ouest. Chaque projet a un README en anglais avec un résumé en français.

---

## Featured

| [Microfinance data warehouse](01-microfinance-data-warehouse) | [Bank branch dashboard](02-bank-branch-performance-dashboard) | [Excel report automation](03-excel-report-automation) |
|:---:|:---:|:---:|
| [![Branch PAR30](01-microfinance-data-warehouse/reports/02_branch_par30.svg)](01-microfinance-data-warehouse) | [![Dashboard](02-bank-branch-performance-dashboard/reports/dashboard_overview.png)](02-bank-branch-performance-dashboard) | [![Excel report](03-excel-report-automation/docs/report_preview.png)](03-excel-report-automation) |
| Star schema, monthly portfolio snapshot, PAR30. Found the branch where a staff handover hid 59 M XOF of losses. | 8 banking KPIs, fair RM scorecard, growth-vs-risk view. Streamlit + DAX. | 18 messy files in 6 formats → one Excel report with live formulas, in 4 seconds. |

## All projects

| # | Project | What it shows | Stack | Data |
|---|---|---|---|---|
| 01 | [**Microfinance data warehouse**](01-microfinance-data-warehouse) | Star schema, SCD type 2, monthly portfolio snapshot, PAR and vintage analysis, 32 data-quality tests incl. exact accounting reconciliation | SQL, DuckDB, Python, pytest | synthetic |
| 02 | [**Bank branch performance dashboard**](02-bank-branch-performance-dashboard) | Streamlit dashboard, 8 banking KPIs, peer-based RM scorecard, uni/bi/trivariate analysis, DAX measures | Streamlit, Plotly, Power BI (DAX) | synthetic |
| 03 | [**Excel report automation**](03-excel-report-automation) | 18 messy depot exports cleaned into one Excel report with live formulas, charts and a data-quality log, verified against ground truth | Python, openpyxl, pandas | synthetic |
| 04 | [**Survey statistical analysis**](04-survey-statistical-analysis) | Reliability, factor analysis, Welch tests, OLS and logistic regression, NPS, key-driver analysis, plain-language interpretation | statsmodels, SciPy | synthetic |
| 05 | [**Sales forecasting with moving holidays**](05-sales-forecasting) | 5 models in rolling backtests, Ramadan / Tabaski regressors, Q1 2026 forecast with intervals and safety stock | SARIMAX, Holt-Winters, gradient boosting | synthetic |
| 06 | [**Explainable credit scoring**](06-credit-scoring) | WoE scorecard vs gradient boosting, out-of-time validation, mobile-money data, profit-based cut-off, fairness audit, reason codes | statsmodels, scikit-learn | synthetic |
| 07 | [**Mobile money analytics and fraud detection**](07-mobile-money-analytics) | 520k transactions: growth, cohort retention, fraud alerting with a fixed budget, agent liquidity | pandas, scikit-learn | synthetic |
| 08 | [**Offline sales dashboard for a small shop**](08-sme-sales-dashboard) | One-file HTML dashboard that works offline and on a phone: margin, peak hours, stock alerts, mobile money, customer credit | JavaScript, SVG, Python | synthetic |
| 09 | [**Staple food prices in West Africa**](09-west-africa-food-prices) | 105k market prices from 330 markets, 2016-2026: surge since 2019, lean-season effect | pandas, HDX API | **real** (WFP) |
| 10 | [**Customer segmentation**](10-customer-segmentation) | RFM + k-means on 391k transactions, five named segments, out-of-time validation, action plan | scikit-learn | **real** (UCI) |

## How these projects are built

* **Business question first.** Every README opens with the decision the analysis supports and ends with what to do about it.
* **Reproducible.** Each project reruns from raw data to charts with one or two commands; random generators are seeded.
* **Tested.** 90 automated tests across the portfolio: data-quality checks, hand-computed KPI checks, leakage checks, and checks that the stated conclusions still hold.
* **Honest about data.** Eight projects use **synthetic** data, generated from documented models and clearly labelled - client data is never published. Two use **real open data** (WFP, UCI), with sources and licences cited.
* **Built for West African realities.** XOF and cedi, mobile money, informal credit, moving religious holidays, the lean season, unreliable connectivity.

## Work with me

Dashboards (Power BI, Streamlit), Excel and reporting automation, statistical analysis, data cleaning and data warehousing.
[Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/) · [GitHub](https://github.com/ZoungranaArnoldOswald)
