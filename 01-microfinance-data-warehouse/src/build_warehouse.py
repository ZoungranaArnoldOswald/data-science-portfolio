"""Build the warehouse: run the SQL layers in order against a DuckDB file.

Usage:  python src/build_warehouse.py            # builds warehouse/mfi.duckdb
"""
from __future__ import annotations

import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
SOURCE = ROOT / "data" / "source"
DB = ROOT / "warehouse" / "mfi.duckdb"

LAYERS = ["00_staging.sql", "01_dimensions.sql", "02_facts.sql", "03_kpi_views.sql"]


def build(db_path: Path = DB) -> duckdb.DuckDBPyConnection:
    if not (SOURCE / "loans.csv").exists():
        raise SystemExit("No source data. Run: python src/generate_source_data.py")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    for layer in LAYERS:
        t0 = time.perf_counter()
        sql = (SQL_DIR / layer).read_text(encoding="utf-8").replace("{source}", SOURCE.as_posix())
        con.execute(sql)
        print(f"  {layer:<20} {time.perf_counter() - t0:6.2f}s")
    return con


def main() -> None:
    print("Building warehouse")
    con = build()
    print("\nRow counts")
    for (table,) in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_type='BASE TABLE' "
        "AND (table_name LIKE 'dim_%' OR table_name LIKE 'fact_%') ORDER BY table_name"
    ).fetchall():
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<26}{n:>10,}")
    con.close()


if __name__ == "__main__":
    main()
