"""Download the UCI "Online Retail II" dataset (real transactions, CC BY 4.0).

Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D - a UK-based online gift retailer, Dec 2009 - Dec 2011.

Usage:  python src/download_data.py   (about 45 MB; converted once to a compressed CSV)
"""
from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
OUT = ROOT / "data" / "raw" / "online_retail_2010_2011.csv.gz"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print("downloading ...")
    raw = urllib.request.urlopen(URL, timeout=300).read()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        name = next(n for n in z.namelist() if n.endswith(".xlsx"))
        print("reading the Excel file (1-2 minutes) ...")
        df = pd.read_excel(z.open(name), sheet_name="Year 2010-2011", dtype={"Invoice": str, "StockCode": str})
    df.to_csv(OUT, index=False, compression="gzip")
    print(f"{len(df):,} rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
