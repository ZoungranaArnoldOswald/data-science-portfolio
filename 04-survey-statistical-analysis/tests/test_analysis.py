"""Checks of the statistical helpers and of the conclusions the README draws."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import analysis as a  # noqa: E402


def test_cronbach_alpha_textbook_values():
    rng = np.random.default_rng(0)
    t = rng.normal(size=5000)
    x = pd.DataFrame({f"i{k}": t + rng.normal(size=5000) for k in range(4)})
    # 4 parallel items with reliability 0.5 each -> alpha = 4*0.5 / (1 + 3*0.5) = 0.8
    assert a.cronbach_alpha(x) == pytest.approx(0.8, abs=0.02)
    identical = pd.DataFrame({"a": [1, 2, 3, 4], "b": [1, 2, 3, 4]})
    assert a.cronbach_alpha(identical) == pytest.approx(1.0)


def test_kmo_and_bartlett_on_noise():
    rng = np.random.default_rng(1)
    x = pd.DataFrame(rng.normal(size=(2000, 6)))
    assert a.kmo(x) == pytest.approx(0.5, abs=0.1)        # no common factor -> KMO near 0.5
    assert a.bartlett(x)[1] > 0.01                          # identity matrix not rejected


@pytest.fixture(scope="module")
def results():
    subprocess.run([sys.executable, str(ROOT / "src" / "analysis.py")], check=True, capture_output=True)
    return json.loads((ROOT / "results" / "results.json").read_text())


def test_reverse_coded_item_is_detected_and_fixed(results):
    assert results["SER4_item_total_before"] < 0 < results["SER4_item_total_after"]


def test_scales_are_reliable_and_valid(results):
    assert all(results[f"alpha_{d}"] > 0.7 for d in a.DIMS)
    assert results["efa_items_on_intended_factor"] == results["efa_items"]


def test_conclusions_hold(results):
    betas = {d: results[f"beta_{d}"] for d in a.DIMS}
    assert sorted(betas, key=betas.get, reverse=True)[:2] == ["NET", "VAL"]
    assert results["gender_p"] > 0.05                      # no gender difference
    assert results["welch_p"] < 0.05                       # regions differ...
    assert results["north_p"] > 0.05                       # ...but not once network quality is controlled
    assert results["or_Postpaid plan"] < 1 and results["or_p_Postpaid plan"] < 0.05
