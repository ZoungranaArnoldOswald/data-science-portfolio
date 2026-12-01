"""Tests: parsing rules, then the whole pipeline against the known ground truth."""
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build_report  # noqa: E402
import cleaning as c  # noqa: E402


@pytest.mark.parametrize("raw,expected", [
    ("1 250 000", 1_250_000), ("4 500 FCFA", 4500), ("1.250.000", 1_250_000), ("12,0", 12.0),
    ("12,5", 12.5), (6900, 6900), ("", None), (None, None), ("n/a", None), ("-3", -3),
])
def test_parse_amount(raw, expected):
    assert c.parse_amount(raw) == expected


@pytest.mark.parametrize("raw,fmt,expected", [
    ("05/03/2025", "%d/%m/%Y", date(2025, 3, 5)), ("2025-03-05", "%Y-%m-%d", date(2025, 3, 5)),
    ("5 mars 2025", "french_text", date(2025, 3, 5)), ("12 Février 2025", "french_text", date(2025, 2, 12)),
    (45721, None, date(2025, 3, 5)), (pd.Timestamp("2025-03-05"), None, date(2025, 3, 5)),
    ("31/02/2025", "%d/%m/%Y", None), ("", None, None),
])
def test_parse_date(raw, fmt, expected):
    assert c.parse_date(raw, fmt) == expected


def test_product_matcher():
    m = c.ProductMatcher(pd.read_csv(ROOT / "input" / "catalogue.csv"), 0.85)
    assert m.match("SPAGHETTI 500G X20")[0] == "Spaghetti 500g x20"          # case
    assert m.match("Huile végétale  5L")[0] == "Huile vegetale 5L"          # accent + double space
    assert m.match("RIZ PARFUM 25KG")[0] == "Riz parfume 25kg"              # typo
    assert m.match("PRODUIT ESSAI PROMO")[0] is None                       # unknown -> never guessed


@pytest.fixture(scope="module")
def pipeline():
    return c.run(ROOT / "input")


def test_recovers_the_true_transactions(pipeline):
    df, _ = pipeline
    truth = pd.read_csv(ROOT / "truth" / "clean_transactions.csv")
    assert len(df) == len(truth)
    assert df.montant.sum() == pytest.approx(truth.montant.sum())
    got = df.groupby(["mois", "depot"]).montant.sum()
    exp = truth.assign(mois=truth.date.str[:7]).groupby(["mois", "depot"]).montant.sum()
    pd.testing.assert_series_equal(got, exp.astype(float), check_names=False)


def test_every_injected_problem_is_caught(pipeline):
    _, log = pipeline
    injected = pd.read_csv(ROOT / "truth" / "injected_issues.csv").groupby("issue").rows.sum()
    found = log.controle.value_counts()
    assert found["Doublon"] == injected["duplicate"]
    assert found["Prix manquant"] == injected["missing_price"]
    assert found["Produit inconnu"] == injected["unknown_product"]


def test_report_workbook(tmp_path):
    path = build_report.build("2025-03", out_dir=tmp_path)
    wb = load_workbook(path)
    assert wb.sheetnames[0] == "Synthèse"
    assert {"Données", "Objectifs", "Par produit", "Contrôle qualité"} <= set(wb.sheetnames)
    assert str(wb["Synthèse"]["A6"].value).startswith("=SUMIFS(")      # live formulas, not pasted values
