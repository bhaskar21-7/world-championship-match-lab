"""Tests for statistical_tests and explanations modules."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.statistical_tests import (
    bootstrap_mean_ci,
    compute_correlations,
    cpl_distribution_summary,
    cpl_to_accuracy,
    detect_outliers,
    game_tactical_counts,
    phase_breakdown,
    player_comparison_stats,
)
from src.explanations import explain_accuracy, explain_chances, explain_moment, explain_repetition


class TestAccuracyFormula:
    def test_zero_cpl_is_100(self):
        assert cpl_to_accuracy(0) == 100.0

    def test_monotonic_decay(self):
        assert cpl_to_accuracy(10) > cpl_to_accuracy(50) > cpl_to_accuracy(200)

    def test_clamped_at_zero(self):
        assert cpl_to_accuracy(5000) == 0.0


class TestBootstrapCI:
    def test_constant_array(self):
        low, high = bootstrap_mean_ci([5.0, 5.0, 5.0, 5.0])
        assert low == 5.0 and high == 5.0

    def test_bounds_contain_mean(self):
        vals = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
        low, high = bootstrap_mean_ci(vals)
        assert low <= 5.0 <= high


class TestProcessedIntegration:
    @pytest.fixture
    def positions(self):
        path = ROOT / "data" / "processed" / "positions.csv"
        if not path.exists():
            pytest.skip("positions.csv not yet generated")
        return pd.read_csv(path)

    def test_overall_cpl_summary(self, positions):
        res = cpl_distribution_summary(positions)
        assert res["n_plies"] == 236
        assert res["mean_cpl_ci95_low"] <= res["mean_cpl"] <= res["mean_cpl_ci95_high"]
        assert 0 < res["accuracy_from_mean_cpl"] <= 100

    def test_player_comparison(self, positions):
        res = player_comparison_stats(positions)
        assert "Gukesh" in res["players"]
        assert "Sindarov" in res["players"]
        assert res["players"]["Gukesh"]["moves"] == 118
        assert res["players"]["Sindarov"]["moves"] == 118
        assert 0.0 <= res["comparison_test"]["p_value"] <= 1.0

    def test_phase_breakdown(self, positions):
        df = phase_breakdown(positions)
        assert set(df["phase"]) == {"opening", "middlegame", "endgame"}
        assert df["plies"].sum() == 236

    def test_correlations(self, positions):
        corrs = compute_correlations(positions)
        assert len(corrs) >= 3
        for item in corrs:
            assert -1.0 <= item["spearman_rho"] <= 1.0

    def test_tactical_counts(self, positions):
        df = game_tactical_counts(positions)
        assert len(df) == 3
        assert (df["captures"] > 0).all()

    def test_outliers(self, positions):
        out = detect_outliers(positions)
        assert len(out) >= 1
        assert out.iloc[0]["centipawn_loss"] >= 20

    def test_explanations_on_real_data(self, positions):
        val_path = ROOT / "data" / "processed" / "validation.json"
        sum_path = ROOT / "data" / "processed" / "game_summary.csv"
        if not val_path.exists() or not sum_path.exists():
            pytest.skip("processed files missing")
        validation = json.loads(val_path.read_text(encoding="utf-8"))
        summary = pd.read_csv(sum_path)
        rep_text = explain_repetition(validation[0], positions)
        assert "threefold" in rep_text.lower()
        chances_text = explain_chances(validation[0], summary.iloc[0])
        assert "evaluation" in chances_text.lower()
        acc_text = explain_accuracy(summary.iloc[0])
        assert "Sindarov" in acc_text and "Gukesh" in acc_text
        crit = positions[positions["critical"]].iloc[0]
        crit["moment_rank"] = "critical"
        mom_text = explain_moment(crit)
        assert "Stockfish" in mom_text
