# Sales Forecasting with Moving Holidays

**Weekly demand forecasting for a beverage distributor in Senegal: five models compared in rolling backtests, a Q1 2026 forecast with prediction intervals, and the safety stock it implies.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-SARIMAX%20%7C%20ETS-4051B5)
![scikit-learn](https://img.shields.io/badge/scikit--learn-gradient%20boosting-F7931E?logo=scikitlearn&logoColor=white)
![Data](https://img.shields.io/badge/data-synthetic-lightgrey)

> 🇫🇷 [Résumé en français plus bas](#-résumé-en-français)

## The problem

The distributor plans its orders with the classic spreadsheet rule: *same week last year, plus growth*. In West Africa that rule breaks every year, because the biggest demand swings come from **Ramadan, Korité and Tabaski, which move about 11 days earlier each year**. Last year's Ramadan dip lands in the wrong weeks, stock runs out at Korité, and the warehouse fills up when sales slow down.

![History](reports/01_history.svg)

## Approach

| Model | Idea |
|---|---|
| Same week last year | The current spreadsheet method - the baseline to beat |
| Holt-Winters | Exponential smoothing with damped trend and yearly seasonality |
| SARIMAX + holidays | Log-sales with trend, Fourier terms for the seasons, and regressors for Ramadan (share of the week fasting), Korité, Tabaski, year-end and planned promotions |
| Trend + gradient boosting | A log-linear trend (which extrapolates) plus gradient-boosted trees on calendar and holiday features (which capture non-linear effects) |
| **Ensemble** | Average of the two previous models |

**Honest evaluation.** Eight rolling-origin backtests: at the start of each quarter of 2024 and 2025, every model is re-fitted on the past only and forecasts the next 13 weeks. Errors are measured with WAPE, MAPE, MASE and bias, separately for holiday weeks. A test checks that no model can see the future.

## Results

| Model | WAPE | Bias | MASE | WAPE, holiday weeks | WAPE, other weeks |
|---|---:|---:|---:|---:|---:|
| Same week last year | 11.0% | -6.4% | 1.13 | 18.2% | 9.9% |
| Holt-Winters | 9.1% | -2.5% | 0.94 | 20.5% | 7.3% |
| SARIMAX + holidays | 7.7% | +1.1% | 0.80 | **8.4%** | 7.6% |
| Trend + gradient boosting | 6.0% | -1.1% | 0.62 | 11.3% | **5.2%** |
| **Ensemble** | **6.0%** | **0.0%** | **0.62** | 9.3% | 5.5% |

![Backtest error](reports/02_backtest_error.svg)

* The ensemble **nearly halves the error** of the spreadsheet method (6.0% vs 11.0% WAPE) and has **no systematic bias**, where the old rule under-forecast by 6%.
* On holiday weeks, methods that only look at last year's calendar miss by about 20%; modelling the holidays explicitly brings this to 8-9%.
* Each model has a strength - boosting on normal weeks, SARIMAX on holidays - and averaging them keeps most of both.

## Q1 2026 forecast

**731,000 cases over the 13 weeks of Q1 2026 (+9.8% on Q1 2025)**, with Ramadan from 18 February and Korité in the week of 22 March. Weekly forecasts, 80% intervals and stock targets are in [`results/forecast_q1_2026.csv`](results/forecast_q1_2026.csv).

![Forecast](reports/04_forecast_q1_2026.svg)

### From forecast to stock

With a two-week supply lead time and a 95% service level, the safety stock needed is driven by forecast error:

| Forecast method | Safety stock needed |
|---|---:|
| Same week last year | 17,983 cases |
| **Ensemble** | **9,695 cases (-46%)** |

The better forecast frees about **8,300 cases** of working capital for the same service level - and the forecast file gives an order-up-to level for every week, already raised before Korité.

## Run it

```bash
pip install -r requirements.txt
python src/generate_sales.py    # synthetic history + 2026 calendar -> data/
python src/forecast.py          # backtests, forecast, charts (about 10 seconds)
pytest -q                       # calendar, leakage and accuracy checks
```

```
05-sales-forecasting/
├── src/
│   ├── generate_sales.py   weekly sales with moving Islamic holidays
│   └── forecast.py         5 models, rolling backtest, forecast, safety stock
├── data/                   weekly_sales.csv, future_calendar.csv
├── results/                backtest scores, Q1 2026 plan, summary.json
├── reports/                charts
└── tests/test_forecast.py
```

## Limitations and next steps

* Holiday dates are approximate civil dates; in production they come from the official announcements and are updated when the moon is sighted.
* One national series here; a real deployment forecasts by depot and product family and reconciles the levels (hierarchical forecasting).
* Promotions are assumed known in advance - the commercial plan must feed the forecast.

## About the data

**Synthetic**: `src/generate_sales.py` (seed 21) builds five years of weekly sales from trend, seasons, holidays, promotions and noise. Holiday dates are real approximate dates for Senegal; the company and volumes are invented.

---

## 🇫🇷 Résumé en français

**Prévision des ventes hebdomadaires d'un distributeur de boissons au Sénégal.**

La méthode habituelle (« même semaine l'an dernier ») échoue parce que le Ramadan, la Korité et la Tabaski avancent d'environ 11 jours chaque année. Cinq modèles sont comparés sur huit tests glissants en 2024-2025 : le modèle retenu (moyenne d'un SARIMAX avec variables de fêtes et d'un modèle tendance + gradient boosting) réduit presque de moitié l’erreur (6,0 % contre 11,0 %) sans biais. La prévision du premier trimestre 2026 est de 731 000 caisses (+9,8 %), avec intervalles de prévision ; elle réduit de 46 % le stock de sécurité nécessaire pour un taux de service de 95 %.

Données **synthétiques**.

---

**Author:** Arnold Zoungrana - data analyst & BI developer, MSc Big Data Analytics (University of Ghana).
[All projects](https://github.com/ZoungranaArnoldOswald/data-science-portfolio) · [Hire me on Fiverr](https://www.fiverr.com/zoungranaarnold) · [LinkedIn](https://www.linkedin.com/in/arnold-oswald-zoungrana-2a3987437/)
