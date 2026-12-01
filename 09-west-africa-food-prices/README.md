# Staple Food Prices in West Africa (WFP open data)

**What a kilo of millet, maize and rice costs in Burkina Faso, Mali, Niger and Senegal - ten years of market prices from 330 markets, from the 2019 baseline through the 2022-2024 surge to October 2026.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-time%20series-150458?logo=pandas&logoColor=white)
![Data](https://img.shields.io/badge/data-real%20open%20data%20(WFP)-0aac23)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

**This project uses real data**: the World Food Programme's market price monitoring (VAM), published on the Humanitarian Data Exchange under the CC BY-IGO licence. 105,753 monthly retail price observations, January 2016 - October 2026.

## Questions

1. How much more do households pay for staple food than before the 2022 shock?
2. Is the rise driven by imported food (rice) or by local cereals?
3. When in the year are prices highest - and how strong is the lean-season effect?

## Key findings

![Price index](reports/01_price_index_by_country.svg)

* **Prices surged in 2022 and again in 2024, and are still well above 2019.** Over the last 12 months, millet costs **+64% more than in 2019 in Burkina Faso**, +35% in Mali, +33% in Senegal and +22% in Niger. Burkina's millet peaked at 417 XOF/kg in September 2024; it was 327 XOF/kg in October 2026.
* **Local cereals rose more than imported rice.** In Burkina Faso, millet (+64%) and maize (+34%) outpaced imported rice (+26%); in Niger and Senegal imported rice rose only 10-11%. The pressure is mostly on locally produced staples - the food of the poorest households - which points to domestic supply conditions rather than world markets alone.
* **The lean season is a predictable price shock.** Millet is dearest in August-September, before the harvest, and cheapest just after. In **Niger the swing is 32%** between the trough (November) and the peak (August); in the other three countries it is 9-13%.

![Millet seasonality](reports/02_millet_seasonality.svg)
![Change vs 2019](reports/03_change_vs_2019.svg)

| Who can use this | How |
|---|---|
| Humanitarian and social-protection programmes | Size cash transfers on current prices, and top them up before the lean season |
| Agri-food traders and processors | Buy and store after the harvest (Oct-Jan), when prices are lowest |
| Microfinance institutions | Time agricultural loan repayments after the harvest, not during the lean season |

Full table (latest price, change vs 2019, year-on-year change, peak) in [`results/price_summary.md`](results/price_summary.md).

## Method

1. **Download** - `src/download_wfp.py` asks the HDX API for each country's latest "Food Prices" file, so a rerun always fetches current data. Sources and update dates are logged in `data/raw/sources.json`.
2. **Harmonise** - retail prices per kg only; product names unified across countries (e.g. "Maize (white)", "Maize (local)" → Maize). All four countries use the CFA franc (XOF), so prices compare directly without currency conversion.
3. **National series** - for each country, staple and month, the **median across markets**, which resists the odd mis-recorded market price.
4. **Index** - 2019 average = 100, the last full year before COVID-19 and the 2022 shock.
5. **Seasonality** - each month's price divided by its centred 12-month moving average, averaged by calendar month over 2016-2025.

## Run it

```bash
pip install -r requirements.txt
python src/download_wfp.py    # ~40 MB of CSV from HDX into data/raw/ (not stored in the repository)
python src/analysis.py        # national series, summary table, seasonal factors, charts
pytest -q
```

The processed national series (`data/national_monthly_prices.csv`, 108 KB) is included, so the results can be checked without downloading.

## Limitations

* Market coverage changes over time (insecurity limits monitoring in parts of Burkina Faso, Mali and Niger); the median is robust but the market mix is not constant.
* Nominal prices: general inflation is not removed. Deflating by the consumer price index is the natural next step.
* Retail prices only; wholesale and producer prices tell a different story for farmers.

## Source and licence

World Food Programme, VAM Food Prices, via the Humanitarian Data Exchange (data.humdata.org), CC BY-IGO. This analysis is independent and not endorsed by WFP.

---

## 🇫🇷 Résumé en français

**Prix des céréales de base au Burkina Faso, au Mali, au Niger et au Sénégal - données réelles du PAM (2016-2026).**

À partir de 105 753 relevés de prix sur 330 marchés : sur les 12 derniers mois, le mil coûte 64 % de plus qu'en 2019 au Burkina Faso, 35 % au Mali, 33 % au Sénégal et 22 % au Niger. Les céréales locales ont davantage augmenté que le riz importé, ce qui pointe vers des causes surtout locales. La soudure est un choc prévisible : le mil est le plus cher en août-septembre, avec un écart de 32 % au Niger entre le creux et le pic. Utile pour calibrer les transferts monétaires, planifier les achats et adapter les échéances des crédits agricoles.

Données **réelles** : PAM / Humanitarian Data Exchange, licence CC BY-IGO.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
