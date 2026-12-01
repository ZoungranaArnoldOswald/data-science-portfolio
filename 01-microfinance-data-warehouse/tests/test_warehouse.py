"""Data-quality tests for the warehouse.

Run:  pytest -q
The warehouse is rebuilt from data/source into a temporary DuckDB file, so the
tests never depend on a stale build.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from build_warehouse import SOURCE, build  # noqa: E402

CUTOFF = "2025-12-31"


@pytest.fixture(scope="session")
def con(tmp_path_factory):
    if not (SOURCE / "loans.csv").exists():          # fresh clone: create the source export first
        import subprocess
        subprocess.run([sys.executable, str(ROOT / "src" / "generate_source_data.py")], check=True)
    db = tmp_path_factory.mktemp("dw") / "test.duckdb"
    c = build(db)
    yield c
    c.close()


def one(con, sql):
    return con.execute(sql).fetchone()[0]


# ------------------------------------------------------------ completeness
@pytest.mark.parametrize("table,csv", [("stg_loans", "loans"), ("stg_repayments", "repayments"),
                                       ("stg_repayment_schedule", "repayment_schedule"), ("stg_clients", "clients")])
def test_staging_matches_source(con, table, csv):
    assert one(con, f"SELECT COUNT(*) FROM {table}") == len(pd.read_csv(SOURCE / f"{csv}.csv"))


def test_every_loan_reaches_the_fact_table(con):
    # Fails if a loan cannot find its client, branch, product or officer version.
    assert one(con, "SELECT COUNT(*) FROM fact_disbursement") == one(con, "SELECT COUNT(*) FROM stg_loans")


# --------------------------------------------------------------- integrity
@pytest.mark.parametrize("table,key", [("dim_branch", "branch_key"), ("dim_product", "product_key"),
                                       ("dim_client", "client_key"), ("dim_officer", "officer_key"),
                                       ("dim_date", "date_key"), ("fact_disbursement", "loan_id"),
                                       ("fact_repayment", "payment_id")])
def test_keys_are_unique(con, table, key):
    assert one(con, f"SELECT COUNT(*) - COUNT(DISTINCT {key}) FROM {table}") == 0


def test_snapshot_grain_is_loan_by_month(con):
    assert one(con, "SELECT COUNT(*) - COUNT(DISTINCT (loan_id, month_end)) FROM fact_portfolio_snapshot") == 0


@pytest.mark.parametrize("fact", ["fact_disbursement", "fact_portfolio_snapshot", "fact_repayment"])
@pytest.mark.parametrize("dim,key", [("dim_branch", "branch_key"), ("dim_product", "product_key"),
                                     ("dim_client", "client_key"), ("dim_officer", "officer_key")])
def test_no_orphan_foreign_keys(con, fact, dim, key):
    assert one(con, f"SELECT COUNT(*) FROM {fact} f LEFT JOIN {dim} d USING ({key}) WHERE d.{key} IS NULL") == 0


# -------------------------------------------------------------------- SCD2
def test_scd2_one_current_row_per_officer(con):
    assert one(con, "SELECT COUNT(*) FROM (SELECT officer_id FROM dim_officer GROUP BY 1 "
                    "HAVING SUM(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1)") == 0


def test_scd2_validity_windows_do_not_overlap(con):
    assert one(con, """
        SELECT COUNT(*) FROM dim_officer a JOIN dim_officer b
          ON a.officer_id = b.officer_id AND a.officer_key < b.officer_key
         AND a.valid_from <= b.valid_to AND b.valid_from <= a.valid_to""") == 0


# ---------------------------------------------------------- business rules
def test_outstanding_is_positive_and_bounded(con):
    assert one(con, """
        SELECT COUNT(*) FROM fact_portfolio_snapshot s JOIN fact_disbursement f USING (loan_id)
        WHERE s.outstanding_principal <= 0 OR s.outstanding_principal > f.scheduled_principal
           OR s.arrears_principal > s.outstanding_principal OR s.days_past_due < 0""") == 0


def test_schedule_amortises_the_principal(con):
    # rounding each instalment to the franc may leave at most 1 XOF per instalment
    assert one(con, "SELECT MAX(ABS(principal - scheduled_principal) - term_months) FROM fact_disbursement") <= 0


def test_par_ratios_are_consistent(con):
    bad = one(con, """SELECT COUNT(*) FROM vw_portfolio_monthly
                     WHERE NOT (COALESCE(par90,0) <= COALESCE(par30,0) AND COALESCE(par30,0) <= COALESCE(par1,0)
                                AND COALESCE(par1,0) <= 1)""")
    assert bad == 0


def test_written_off_loans_leave_the_book(con):
    assert one(con, """SELECT COUNT(*) FROM fact_portfolio_snapshot s
                      JOIN (SELECT loan_id, month_end AS wo FROM fact_portfolio_snapshot WHERE is_written_off) w
                      USING (loan_id) WHERE s.month_end > w.wo""") == 0


def test_principal_reconciles(con):
    """Every franc disbursed is either repaid, still outstanding, or written off."""
    disbursed = one(con, "SELECT SUM(scheduled_principal) FROM fact_disbursement")
    repaid = one(con, f"SELECT SUM(principal_part) FROM fact_repayment WHERE NOT is_recovery AND payment_date <= '{CUTOFF}'")
    outstanding = one(con, f"SELECT SUM(outstanding_principal) FROM fact_portfolio_snapshot "
                           f"WHERE month_end = '{CUTOFF}' AND NOT is_written_off")
    written_off = one(con, "SELECT SUM(outstanding_principal) FROM fact_portfolio_snapshot WHERE is_written_off")
    assert disbursed == repaid + outstanding + written_off
