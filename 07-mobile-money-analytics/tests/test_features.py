"""Fraud features must be computed from the past only and mean what they say."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import analysis as a  # noqa: E402


def toy():
    t = pd.Timestamp("2025-03-01 01:00")
    rows = [  # a takeover-like burst: 4 transfers in 30 minutes at night to new people
        ("T1", t, "U1", "p2p", 5_000, "U9"), ("T2", t + pd.Timedelta(minutes=10), "U1", "p2p", 90_000, "U2"),
        ("T3", t + pd.Timedelta(minutes=20), "U1", "p2p", 95_000, "U3"),
        ("T4", t + pd.Timedelta(minutes=30), "U1", "p2p", 98_000, "U4"),
        ("T5", t + pd.Timedelta(hours=12), "U5", "p2p", 199_000, "U6"),       # near the limit
    ]
    df = pd.DataFrame(rows, columns=["tx_id", "ts", "user_id", "type", "amount", "counterparty"])
    df["fraud_pattern"], df["is_fraud"] = "", 0
    return df


def test_velocity_counts_only_previous_transactions():
    f = a.fraud_features(toy()).set_index("tx_id")
    assert f.loc["T1", "tx_last_hour"] == 0 and f.loc["T4", "tx_last_hour"] == 3


def test_flags():
    f = a.fraud_features(toy()).set_index("tx_id")
    assert f.loc["T2", "new_counterparty"] == 1
    assert f.loc["T2", "night"] == 1
    assert f.loc["T5", "near_limit"] == 1 and f.loc["T2", "near_limit"] == 0
    assert f.loc["T1", "amount_vs_usual"] == 0                       # no history yet -> neutral
    assert f.loc["T2", "amount_vs_usual"] > 2                         # 18x the usual amount


def test_rules_rank_the_burst_above_normal_activity():
    f = a.fraud_features(toy())
    s = a.rules_score(f).set_axis(f.tx_id)
    assert s["T4"] > s["T1"]
