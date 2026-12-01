# Sales Dashboard for a Small Shop (offline, one HTML file)

**An interactive sales dashboard for a neighbourhood mini-market in Ouagadougou - sales, margin, peak hours, stock alerts, mobile-money adoption and customer credit - delivered as a single HTML file that opens in any browser, works offline and runs on a phone.**

![HTML](https://img.shields.io/badge/HTML%20%2B%20JavaScript-no%20framework-E34F26?logo=html5&logoColor=white)
![Python](https://img.shields.io/badge/Python-data%20prep-3776AB?logo=python&logoColor=white)
![Offline](https://img.shields.io/badge/works-offline-0aac23)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

![Dashboard](docs/dashboard_desktop.png)

## Why this design

Small shop owners in West Africa rarely have a BI licence, a server or a reliable connection - but almost all have a smartphone. So the dashboard is:

* **one file** (`dashboard/index.html`, 77 KB) with the data inside - send it on WhatsApp, open it, done;
* **offline** - no server, no library downloaded from the internet, no account;
* **in French**, in XOF, with the local realities that matter: **mobile money** next to cash, and the **credit book** (*carnet*) of customers who buy now and pay later;
* **mobile-first** - the layout adapts to a phone screen.

## What the owner sees

| Section | Question it answers |
|---|---|
| 6 KPI tiles | How much did I sell and earn? How many tickets, what average basket, how much is owed to me? |
| *À retenir* | Four plain-language findings, recomputed for the chosen period |
| Monthly sales by payment method | Is mobile money replacing cash? |
| Where the margin comes from | Which shelves make money, which only make turnover? |
| When customers buy | Day x hour heat map, to staff the till and restock at the right time |
| Top 10 products by gross margin | What to never run out of |
| Stock alerts | What to reorder now, with *days of sales covered* and a status (icon + label, not colour alone) |
| Customer credit | Who owes what, and who has not been back for 60 days |

Filters (period, category, payment method) update everything, and every bar and cell has a tooltip.

## What it reveals for this shop (2025)

* **136 M XOF of sales, 23.4 M XOF gross margin (17.2%)**, 29,295 tickets, an average basket of about 4,600 XOF.
* **Mobile money went from 19% of sales in January to 40% in December.** Display the merchant number and accept QR payments at every till.
* **Cereals and flour are 29% of sales at only 10% margin**, while hygiene products earn 27% and biscuits & sweets 32% - put the high-margin shelves near the till.
* **17:00-20:00 brings 35% of the day's sales**: second cashier and full shelves before 17:00, especially Friday and Saturday.
* **2.3 M XOF is owed by credit customers**; the balance of those who have not been back for 60 days comes first in the follow-up list.

<p align="center"><img src="docs/dashboard_mobile.png" width="300" alt="Dashboard on a phone"></p>

Full page: [docs/dashboard_full.png](docs/dashboard_full.png)

## Run it

```bash
pip install -r requirements.txt
python src/generate_shop_data.py     # one year of synthetic sales -> data/
python src/build_dashboard.py        # -> dashboard/index.html
pytest -q                            # the embedded numbers add up to the raw sales
```

Then open `dashboard/index.html` in a browser. To plug in a real shop, replace the three files in `data/` with an export of the cash register (sales lines, products, credit book) and rebuild.

```
08-sme-sales-dashboard/
├── src/
│   ├── generate_shop_data.py   synthetic sales lines, catalogue, stock, credit book
│   └── build_dashboard.py      aggregates the data and injects it into the template
├── dashboard/
│   ├── template.html           HTML, CSS and hand-written SVG charts (no framework)
│   └── index.html              the finished, self-contained dashboard
├── data/                       sales_lines.csv.gz (76,000 lines), products.csv, customer_credit.csv
└── docs/                       screenshots
```

## About the data

**Synthetic**: `src/generate_shop_data.py` (seed 3). "Supérette Laafi" is a fictional shop; products, prices, customers and sales are invented, with patterns typical of a Ouagadougou neighbourhood shop (salary-day peaks, Ramadan, Tabaski and year-end).

---

## 🇫🇷 Résumé en français

**Tableau de bord des ventes pour une petite supérette, en un seul fichier HTML qui fonctionne hors connexion et sur téléphone.**

Chiffre d'affaires et marge, ventes par mode de paiement (espèces, mobile money, crédit client), rayons qui font la marge, heures d'affluence, top produits, alertes de rupture de stock et suivi du carnet de crédit des clients. Des filtres (période, catégorie, mode de paiement) mettent tout à jour et un encadré « À retenir » résume les conclusions en langage simple. Le fichier s'envoie par WhatsApp et s'ouvre dans n'importe quel navigateur, sans serveur ni abonnement.

Données **synthétiques** - « Supérette Laafi » est une boutique fictive.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
