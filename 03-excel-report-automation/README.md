# Excel Report Automation with Python

**Turns 18 messy monthly sales exports from 6 depots, in 6 different formats, into one formatted Excel report with live formulas, charts and a full data-quality log - in about 4 seconds.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-openpyxl-217346?logo=microsoftexcel&logoColor=white)
![Tests](https://img.shields.io/badge/tests-22%20passing-0aac23)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

![Report preview](docs/report_preview.png)

## The problem

A food and beverage distributor in Côte d'Ivoire receives a sales export from each of its six depots every month. Each depot's system exports differently, and every month someone spends hours copying, fixing and pasting into the head-office workbook:

| Depot | What its export looks like |
|---|---|
| Abidjan Yopougon | CSV with `;`, French dates, amounts written `1 250 000` |
| Abidjan Treichville | Excel file with two title rows above the header, UPPERCASE columns |
| Bouaké | CSV with ISO dates, prices like `4 500 FCFA`, misspelt product names, test lines |
| Yamoussoukro | Excel with dates as text (`5 mars 2025`), trailing spaces, rows exported twice |
| San-Pédro | Returns in a separate `Type` column, some unit prices missing |
| Korhogo | Latin-1 encoded CSV, quantities like `12,0` |

## The solution

```bash
python src/build_report.py --month 2025-03
```

1. **Reads** every file of the month, whatever its format, using a per-depot recipe in [`config.toml`](config.toml). A new depot is a new block of configuration, not new code.
2. **Cleans** it: amounts, dates in any format, product names matched to the catalogue (fuzzy matching with a safety threshold - unknown products are rejected, never guessed), returns made negative, missing prices taken from the catalogue, duplicates removed.
3. **Logs every correction** - file, line, original value, action taken - so nothing is changed silently.
4. **Writes the report** ([example](output/Rapport_ventes_2025-03.xlsx)) in French for the head-office team:

| Sheet | Content |
|---|---|
| **Synthèse** | 7 KPI tiles, performance by depot vs. target and vs. last month, colour-coded achievement, monthly trend, two native Excel charts |
| **Par produit** | Quantity, revenue, share and rank per product, with data bars |
| **Données** | The 4,339 clean transactions as a filterable Excel table, each traced to its source file and line |
| **Objectifs** | Targets per depot and month - editable inputs in blue |
| **Contrôle qualité** | Count of each check and the detailed log of all 176 corrections |

Every figure is a **live Excel formula** (4,501 of them, zero errors after recalculation). Change a target or the report month and the whole workbook updates - it is a working tool, not a pasted picture.

## Does the cleaning really work?

The sample generator also writes the **true** transactions before it messes them up. The tests check that the pipeline gets back exactly to the truth:

* **4,339 / 4,339 transactions recovered, 333,926,400 XOF to the franc**, for every depot and month;
* every planted duplicate (22), missing price (18) and unknown product (6) is caught and logged;
* 104 misspelt product names corrected, each logged with its similarity score.

## What the March 2025 report says

* Sales **111.2 M XOF**, +4.2% on February, but only **92.6% of target**.
* **Korhogo** fell 23% month-on-month (83% of target) and **Yopougon**, the largest depot, reached only 84% - the two depots to call first.
* **Yamoussoukro** is the only depot above target (105%), up 36% on February.

## Run it

```bash
pip install -r requirements.txt
python src/make_sample_inputs.py          # recreate the messy sample files (optional, they are included)
python src/build_report.py                # -> output/Rapport_ventes_2025-03.xlsx
pytest -q                                 # 22 tests
```

```
excel-report-automation/
├── config.toml                 how to read each depot's export
├── src/
│   ├── cleaning.py             parsing, matching, de-duplication, issue log
│   ├── build_report.py         the Excel workbook (openpyxl)
│   └── make_sample_inputs.py   messy sample files + ground truth
├── input/2025-01 … 2025-03/    18 depot exports, catalogue, targets
├── output/                     generated report
├── truth/                      what the cleaning must recover (used by the tests)
└── tests/test_cleaning.py
```

## Adapting it to your business

The same pattern works for any recurring Excel or CSV consolidation: branch reports for a bank or a microfinance institution, stock positions, payroll inputs, Mobile Money settlement files. Only `config.toml` and the report layout change.

## About the data

**Synthetic**: the company, clients and figures are invented by `src/make_sample_inputs.py` (seed 11). Depot towns are real places in Côte d'Ivoire. The project reflects the kind of workbook automation I did for a bank's management-control team during an internship, rebuilt on fictitious data.

---

## 🇫🇷 Résumé en français

**Automatisation d'un rapport Excel mensuel avec Python.**

Chaque mois, six dépôts envoient leurs ventes dans six formats différents (CSV ou Excel, dates en texte, montants « 1 250 000 FCFA », doublons, prix manquants, noms de produits mal orthographiés). Le script lit tous les fichiers, nettoie et contrôle les données, trace chaque correction, puis produit en quelques secondes un classeur Excel en français : synthèse avec indicateurs et graphiques, analyse par dépôt et par produit, données nettoyées et journal de contrôle qualité. Toutes les valeurs sont des formules Excel : modifier un objectif ou le mois du rapport recalcule tout.

Les tests vérifient que le nettoyage retrouve exactement les vraies transactions (4 339 lignes, 333 926 400 XOF). Données **synthétiques**.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
