# Microfinance Data Warehouse

**A star-schema data warehouse for a West African microfinance institution, built from a core-banking export: ETL in SQL, a monthly portfolio snapshot, portfolio-at-risk (PAR) KPIs, and 32 automated data-quality tests.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Tests](https://img.shields.io/badge/data%20tests-32%20passing-0aac23)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

---

## The business question

A microfinance institution (MFI) with 12 branches in Burkina Faso runs its daily operations on a core-banking system. Management asks the questions every MFI asks:

* How big is our loan portfolio and how much of it is **at risk** (PAR30)?
* Which **branch, loan officer or product** is driving the risk?
* Are **new loans** worse than old ones, or is it the same loans getting older?
* How are clients **repaying** - cash at the counter or mobile money?

The operational system can't answer these: it stores loans and payments, not month-end positions. This project builds the layer that can.

## Key results (31 December 2025)

| KPI | Value |
|---|---|
| Gross loan portfolio | **1.94 billion XOF**, 4,351 active loans |
| PAR1 / PAR30 / PAR90 | 9.9% / **3.4%** / 1.1% |
| Write-off ratio, last 12 months | 5.4% |
| Repayments through mobile money | **56%** of value (33% in January 2023) |

**What the warehouse revealed**

1. **A staff handover broke one branch.** In March 2025 two senior loan officers left Bobo-Dioulasso Colsama (BOB2) and their portfolio went to two new hires. PAR30 at BOB2 jumped from **6% to 26% in two months**.
2. **PAR alone hides the damage.** By December BOB2 looks healthy again (3.2%), only because the bad loans passed 180 days and were **written off: 59 million XOF, 57% of all write-offs in 2025**. The monthly snapshot and the write-off ratio make the loss visible; a single PAR figure would not.
3. **Newer loans go delinquent faster.** Vintage analysis shows 15% of loans disbursed in H1 2025 had already been 30+ days late after six months, against 12% for H1 2023 - a signal to tighten follow-up before it shows in PAR.
4. **Mobile money is now the main repayment channel**, which argues for mobile-money reminders and automatic matching of payments to instalments.

![Portfolio and PAR](reports/01_portfolio_and_par.svg)
![Branch PAR30](reports/02_branch_par30.svg)
![Vintage curves](reports/03_vintage_ever30.svg)
![Branch scorecard](reports/05_branch_scorecard.svg)
![Mobile money share](reports/04_mobile_money_share.svg)

## Architecture

```mermaid
flowchart LR
    A[Core-banking export<br/>8 CSV files] --> B[00 Staging<br/>typed copies]
    B --> C[01 Dimensions<br/>date, branch, product,<br/>client, officer SCD2]
    B --> D[02 Facts<br/>disbursement, repayment,<br/>monthly portfolio snapshot]
    C --> D
    D --> E[03 KPI views<br/>PAR, vintage, scorecards,<br/>channel mix]
    E --> F[Reports and BI<br/>charts, Power BI, Streamlit]
    D -.-> T[32 data-quality tests<br/>pytest]
```

## Data model

```mermaid
erDiagram
    dim_date ||--o{ fact_disbursement : date_key
    dim_date ||--o{ fact_portfolio_snapshot : date_key
    dim_date ||--o{ fact_repayment : date_key
    dim_branch ||--o{ fact_disbursement : branch_key
    dim_branch ||--o{ fact_portfolio_snapshot : branch_key
    dim_product ||--o{ fact_disbursement : product_key
    dim_client ||--o{ fact_disbursement : client_key
    dim_officer ||--o{ fact_disbursement : officer_key
    dim_officer ||--o{ fact_portfolio_snapshot : officer_key

    fact_disbursement {
        string loan_id PK
        int date_key FK
        bigint principal
        int term_months
        int loan_cycle
    }
    fact_portfolio_snapshot {
        int date_key FK "month-end"
        string loan_id
        bigint outstanding_principal
        int days_past_due
        string par_bucket
        bool is_written_off
    }
    fact_repayment {
        string payment_id PK
        bigint principal_part
        bigint interest_part
        string channel
        int days_late
        bool is_recovery
    }
    dim_officer {
        int officer_key PK
        string officer_id
        string branch_code
        date valid_from
        date valid_to
        bool is_current
    }
```

| Table | Grain | Rows |
|---|---|---:|
| `fact_disbursement` | one loan | 16,096 |
| `fact_portfolio_snapshot` | one loan at one month-end | 122,735 |
| `fact_repayment` | one repayment | 134,229 |
| `dim_officer` | one officer *per branch assignment* (SCD type 2) | 41 |

## KPI definitions

| KPI | Definition |
|---|---|
| Gross loan portfolio (GLP) | Outstanding principal of all loans not written off, at month-end |
| PAR n | Outstanding principal of loans with at least one instalment more than *n* days late, divided by GLP |
| Days past due | Days between the month-end and the oldest unpaid instalment due date |
| Write-off | A loan is written off at the first month-end it passes 180 days past due, then leaves the book |
| Write-off ratio (12 m) | Write-offs over the last 12 months / average GLP over the same months |
| Ever-30 (vintage) | Share of a disbursement cohort that has been 30+ days late at least once by month *n* on book |

## Design decisions

* **Periodic snapshot fact.** PAR is a stock, not a flow. `fact_portfolio_snapshot` stores every loan's position at every month-end, computed in SQL from the repayment schedule and the payments. Any month can be re-reported exactly as it was.
* **SCD type 2 for loan officers.** Officers move between branches. Each loan points to the officer *version* valid on the disbursement date, so history is never rewritten when someone is transferred - which is exactly what lets the BOB2 handover show up.
* **Write-off rule in the model, not in a report.** Written-off loans leave the snapshot, and their payments are flagged as recoveries.
* **No left-censoring in vintages.** Loans disbursed before the snapshot window are excluded from vintage curves, because their first months were never observed.
* **Data minimisation.** Client names stay in staging; the warehouse keeps only the attributes analysis needs.

## Data-quality tests (32, all passing)

`pytest` rebuilds the warehouse in a temporary database and checks:

* **Completeness** - every source row lands in staging; every loan reaches the fact table.
* **Integrity** - unique keys, snapshot grain, no orphan foreign keys in any fact.
* **SCD2** - exactly one current row per officer, no overlapping validity windows.
* **Business rules** - outstanding between 0 and principal, arrears never above outstanding, PAR90 ≤ PAR30 ≤ PAR1.
* **Accounting reconciliation** - every franc disbursed is repaid, still outstanding, or written off (exact match).

## Run it

```bash
pip install -r requirements.txt
python run_pipeline.py        # generate data -> build warehouse -> run tests -> draw charts
```

Then query the warehouse directly:

```bash
python -c "import duckdb; print(duckdb.connect('warehouse/mfi.duckdb').sql('SELECT * FROM vw_branch_scorecard'))"
```

```
microfinance-data-warehouse/
├── run_pipeline.py              one-command rebuild
├── src/
│   ├── generate_source_data.py  synthetic core-banking export
│   ├── build_warehouse.py       runs the SQL layers
│   └── report.py                charts + KPI summary
├── sql/
│   ├── 00_staging.sql
│   ├── 01_dimensions.sql        incl. SCD2 officer dimension
│   ├── 02_facts.sql             incl. monthly portfolio snapshot
│   └── 03_kpi_views.sql         PAR, vintage, scorecards, channel mix
├── tests/test_warehouse.py      32 data-quality tests
├── data/sample/                 first 50 rows of each source file
└── reports/                     charts and KPI summary
```

## Taking it to production

* Load from the real core-banking database instead of CSV (same staging contract).
* Run on **PostgreSQL** or a cloud warehouse; the SQL uses standard window functions and `FILTER` clauses that port with minor syntax changes.
* Schedule nightly with **Airflow** or **dbt**, switch the snapshot to an incremental load of the latest month only.
* Connect **Power BI** to the KPI views for branch managers; send an alert when a branch crosses 5% PAR30.

## About the data

All data is **synthetic**, produced by `src/generate_source_data.py` (seed 42) to behave like a real MFI portfolio. Town names are real places in Burkina Faso; the institution, clients, officers and figures are invented. The patterns described above were planted in the generator and recovered by the warehouse, which is how the model was validated.

---

## 🇫🇷 Résumé en français

**Entrepôt de données (data warehouse) pour une institution de microfinance d'Afrique de l'Ouest.**

À partir d'un export du système bancaire (prêts, échéanciers, remboursements), le projet construit un modèle en étoile en SQL : dimensions (agences, produits, clients, agents de crédit avec historisation SCD type 2), faits de décaissement et de remboursement, et une **photographie mensuelle du portefeuille** qui permet de calculer le PAR30, les passages en perte et les courbes de vintage. 32 tests automatiques vérifient la qualité des données, jusqu'au rapprochement comptable exact entre montants décaissés, remboursés, en cours et passés en perte.

Ce que l'analyse montre : après le départ de deux agents expérimentés en mars 2025, le PAR30 de l'agence Bobo-Dioulasso Colsama passe de 6 % à 26 % en deux mois, puis « redescend » uniquement parce que les prêts sont passés en perte (59 millions XOF, 57 % des pertes de 2025). Le mobile money représente désormais 56 % des remboursements.

Données **synthétiques** (générées par le script fourni), aucune donnée client réelle.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
