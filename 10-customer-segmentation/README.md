# Customer Segmentation on Real E-commerce Data

**RFM features and k-means clustering on 391,000 real transactions of an online retailer, turned into five named customer segments with an action plan - and checked out of time: do the segments predict what customers do next?**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-k--means-F7931E?logo=scikitlearn&logoColor=white)
![Data](https://img.shields.io/badge/data-real%20(UCI%20Online%20Retail%20II)-0aac23)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

**This project uses real data**: *Online Retail II* (UCI Machine Learning Repository, CC BY 4.0) - every transaction of a UK online gift retailer, December 2010 - December 2011, mostly sold to small shops and wholesalers.

## The question

Marketing treats every customer the same way. Which groups of customers really exist, how much is each worth, and what should be done for each?

## Results

Segments are built on the customers' behaviour from December 2010 to August 2011 (3,314 customers), then **checked against what the same customers did from September to December 2011** - data the model never saw.

| Segment | Customers | Share of revenue | Median profile | Bought again (Sep-Dec) | Revenue per customer (Sep-Dec) |
|---|---:|---:|---|---:|---:|
| **Champions** | 14% | **60%** | ordered 8 times, last order 14 days ago | **93%** | **£3,674** |
| Big-basket occasionals | 15% | 16% | 2 orders, £624 per order, last 3 months ago | 55% | £625 |
| Loyal regulars | 24% | 16% | 3 smaller orders, last 47 days ago | 73% | £531 |
| New customers | 20% | 3% | 1 order, joined ~2 months ago | 49% | £572 |
| Dormant | 26% | 5% | 1 order, 6 months ago | 37% | £167 |

![Segments](reports/01_segments_share.svg)
![Profiles](reports/02_segment_profiles.svg)
![Validation](reports/03_out_of_time_validation.svg)

**The segments hold up out of time**: 93% of Champions bought again in the next three months against 37% of Dormant customers, and Champions spent 22 times more per head. A segmentation that did not predict behaviour would be decoration; this one can steer budgets.

## What to do with each segment

| Segment | Action |
|---|---|
| Champions | Account manager, early access to new ranges, never discount by default - protect the 60% |
| Big-basket occasionals | Reminder campaigns timed on their order cycle; volume offers to increase frequency |
| Loyal regulars | Cross-sell to raise the basket (bundles, "frequently bought together") |
| New customers | Welcome sequence aimed at the second order - the step where half of them stop |
| Dormant | One low-cost win-back campaign, then stop spending on them |

## Method

1. **Cleaning** (541,910 → 391,150 rows): drop rows without a customer ID, cancellations (invoices starting with C), returns and zero prices, postage, fees and manual adjustments, and exact duplicates.
2. **Features per customer** at the snapshot date (1 September 2011), computed only from earlier transactions: recency, frequency (orders), monetary value, average order value, tenure.
3. **Transformation**: heavy-tailed variables winsorised at the 99.5th percentile and log-transformed, recency square-rooted, all standardised.
4. **Number of segments**: silhouette and inertia for k = 2-8 ([table](results/k_selection.md)). Silhouette is highest at k = 2 (0.32), which only separates "good" from "bad" customers; k = 5 (0.27, the best of k = 4-6) gives segments a marketing team can act on. The trade-off is stated, not hidden.
5. **Naming**: explicit rules on the median profile (highest value and frequency = Champions, longest since last order = Dormant, shortest tenure = New...), so names stay correct if the model is re-run.
6. **Out-of-time validation** on September - December 2011.

## Run it

```bash
pip install -r requirements.txt
python src/download_data.py     # downloads the dataset from UCI (45 MB, not stored in the repository)
python src/segmentation.py      # cleaning, features, k selection, clustering, validation, charts
pytest -q
```

The resulting customer table (`data/customer_segments.csv`: features, segment and next-period behaviour for each customer) is included.

## Limitations

* Revenue, not margin: product costs are not in the data.
* The retailer sells mostly to businesses, so "customers" are often shops; the same method applies to consumers with different thresholds.
* The September-December window includes the Christmas peak, which lifts every segment's next-period spend.

## Source

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D - licence CC BY 4.0.

---

## 🇫🇷 Résumé en français

**Segmentation clients sur des données réelles de e-commerce (UCI Online Retail II).**

Après nettoyage de 541 910 lignes de transactions, chaque client est décrit par sa récence, sa fréquence, son montant d'achat, son panier moyen et son ancienneté, puis classé par k-means en cinq segments nommés : Champions (14 % des clients, 60 % du chiffre d'affaires), gros paniers occasionnels, réguliers fidèles, nouveaux clients et clients dormants. Validation hors période : 93 % des Champions ont racheté dans les trois mois suivants contre 37 % des dormants. Chaque segment reçoit un plan d'action concret.

Données **réelles** : UCI Machine Learning Repository, licence CC BY 4.0.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
