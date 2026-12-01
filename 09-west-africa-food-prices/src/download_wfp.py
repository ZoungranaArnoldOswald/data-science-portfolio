"""Download WFP market food prices for four WAEMU countries from HDX (open data).

Source: World Food Programme - VAM food prices, published on the Humanitarian
Data Exchange (data.humdata.org), licence CC BY-IGO. The script asks the HDX
API for each country's dataset and downloads its "Food Prices" CSV, so it keeps
working when HDX publishes a new version.

Usage:  python src/download_wfp.py
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
COUNTRIES = {"BFA": "burkina-faso", "MLI": "mali", "NER": "niger", "SEN": "senegal"}
API = "https://data.humdata.org/api/3/action/package_show?id=wfp-food-prices-for-{}"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    meta = {}
    for iso, slug in COUNTRIES.items():
        with urllib.request.urlopen(API.format(slug), timeout=60) as r:
            pkg = json.load(r)["result"]
        res = next(x for x in pkg["resources"] if x["format"].lower() == "csv" and "food prices" in x["name"].lower())
        out = RAW / f"wfp_food_prices_{iso.lower()}.csv"
        urllib.request.urlretrieve(res["url"], out)
        meta[iso] = {"dataset": pkg["title"], "url": res["url"], "last_modified": res.get("last_modified"),
                     "license": pkg.get("license_title")}
        print(f"{iso}: {out.stat().st_size/1e6:.1f} MB  (updated {res.get('last_modified', '?')[:10]})")
    (RAW / "sources.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
