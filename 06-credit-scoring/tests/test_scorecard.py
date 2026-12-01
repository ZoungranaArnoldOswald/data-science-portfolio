"""Tests for the binning, the points scaling and the model guard-rails."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import scorecard as s  # noqa: E402


def test_points_scaling():
    # odds 50:1 must score 600 and doubling the odds must add PDO = 20 points
    p50 = 1 / 51
    assert s.OFFSET + s.FACTOR * np.log((1 - p50) / p50) == pytest.approx(600)
    p100 = 1 / 101
    assert s.OFFSET + s.FACTOR * np.log((1 - p100) / p100) == pytest.approx(620)


def test_monotonic_binning_gives_monotonic_bad_rates():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.uniform(0, 1, 20000))
    y = pd.Series((rng.random(20000) < 0.02 + 0.1 * x).astype(int))
    edges = s.monotonic_edges(x, y)
    rate = y.groupby(pd.cut(x, edges, include_lowest=True), observed=False).mean()
    assert rate.is_monotonic_increasing and len(rate) >= 3


def test_woe_sign_convention():
    t = s.woe_table(pd.Series(["a"] * 100 + ["b"] * 100), pd.Series([0] * 95 + [1] * 5 + [0] * 80 + [1] * 20))
    assert t.loc["a", "woe"] > 0 > t.loc["b", "woe"]          # positive WoE = safer


@pytest.fixture(scope="module")
def results():
    subprocess.run([sys.executable, str(ROOT / "src" / "scorecard.py")], check=True, capture_output=True)
    return json.loads((ROOT / "results" / "results.json").read_text())


def test_gender_is_never_a_model_input(results):
    assert "gender" not in s.NUMERIC + s.CATEGORICAL
    assert 0.8 <= results["approval_ratio_F_over_M"] <= 1.25     # four-fifths rule


def test_out_of_time_performance(results):
    assert results["oot_scorecard_AUC"] > 0.70
    assert results["profit_best"] > results["profit_all"]
