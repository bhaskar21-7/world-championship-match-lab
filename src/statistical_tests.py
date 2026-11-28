"""Statistical analysis, accuracy metrics, confidence intervals, and correlations.

All methods are chosen for skewed chess centipawn-loss distributions (non-parametric
medians, IQRs, Spearman rank correlations, Mann-Whitney U tests, and bootstrap CIs).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats


def cpl_to_accuracy(cpl: float) -> float:
    """Transparent exponential CPL-to-accuracy score on a 0-100 scale.

    Formula: 103.1668 * exp(-0.04354 * cpl) - 3.1669, clamped to [0, 100].
    Note: This is a descriptive transformation of centipawn loss, NOT an official
    FIDE or Chess.com CAPS score. It is most meaningful when comparing games
    analysed by the same engine at the same depth (Stockfish 19, depth 16).
    """
    raw = 103.1668 * math.exp(-0.04354 * max(0.0, float(cpl))) - 3.1669
    return round(max(0.0, min(100.0, raw)), 2)


def bootstrap_mean_ci(
    values: np.ndarray | pd.Series,
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    """Non-parametric percentile bootstrap confidence interval for the mean."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if len(arr) == 0:
        return (float("nan"), float("nan"))
    if len(arr) == 1:
        return (float(arr[0]), float(arr[0]))
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot, dtype=float)
    n = len(arr)
    for i in range(n_boot):
        sample = arr[rng.integers(0, n, size=n)]
        means[i] = np.mean(sample)
    low = float(np.percentile(means, 100 * (alpha / 2)))
    high = float(np.percentile(means, 100 * (1 - alpha / 2)))
    return round(low, 2), round(high, 2)


def cpl_distribution_summary(positions: pd.DataFrame) -> dict[str, Any]:
    """Descriptive statistics for centipawn loss across the entire dataset."""
    cpl = positions["centipawn_loss"].astype(float)
    ci_low, ci_high = bootstrap_mean_ci(cpl)
    return {
        "n_plies": int(len(cpl)),
        "mean_cpl": round(float(cpl.mean()), 2),
        "mean_cpl_ci95_low": ci_low,
        "mean_cpl_ci95_high": ci_high,
        "std_cpl": round(float(cpl.std(ddof=1)), 2),
        "median_cpl": round(float(cpl.median()), 2),
        "iqr_cpl": round(float(cpl.quantile(0.75) - cpl.quantile(0.25)), 2),
        "p90_cpl": round(float(cpl.quantile(0.90)), 2),
        "p95_cpl": round(float(cpl.quantile(0.95)), 2),
        "max_cpl": int(cpl.max()),
        "zero_cpl_rate_pct": round(float((cpl == 0).mean() * 100), 1),
        "engine_best_agreement_pct": round(float(positions["is_engine_best"].mean() * 100), 1),
        "accuracy_from_mean_cpl": cpl_to_accuracy(float(cpl.mean())),
    }


def player_comparison_stats(positions: pd.DataFrame) -> dict[str, Any]:
    """Compare Gukesh and Sindarov using descriptive stats and Mann-Whitney U test."""
    df = positions.copy()
    df["player"] = df["mover"].map(
        lambda name: "Gukesh" if "Gukesh" in str(name) else "Sindarov" if "Sindarov" in str(name) else str(name)
    )
    players = {}
    for player, sub in df.groupby("player"):
        cpl = sub["centipawn_loss"].astype(float)
        ci_low, ci_high = bootstrap_mean_ci(cpl)
        players[player] = {
            "moves": int(len(sub)),
            "as_white": int((sub["side_to_move"] == "White").sum()),
            "as_black": int((sub["side_to_move"] == "Black").sum()),
            "mean_cpl": round(float(cpl.mean()), 2),
            "mean_cpl_ci95": [ci_low, ci_high],
            "median_cpl": round(float(cpl.median()), 2),
            "iqr_cpl": round(float(cpl.quantile(0.75) - cpl.quantile(0.25)), 2),
            "std_cpl": round(float(cpl.std(ddof=1)), 2),
            "max_cpl": int(cpl.max()),
            "engine_best_rate_pct": round(float(sub["is_engine_best"].mean() * 100), 1),
            "accuracy_from_mean_cpl": cpl_to_accuracy(float(cpl.mean())),
            "mean_move_accuracy": round(float(cpl.map(cpl_to_accuracy).mean()), 2),
            "inaccuracies": int((sub["error_band"] == "inaccuracy").sum()),
            "mistakes": int((sub["error_band"] == "mistake").sum()),
            "blunders": int((sub["error_band"] == "blunder").sum()),
        }

    g_cpl = df[df["player"] == "Gukesh"]["centipawn_loss"].astype(float)
    s_cpl = df[df["player"] == "Sindarov"]["centipawn_loss"].astype(float)
    if len(g_cpl) > 0 and len(s_cpl) > 0:
        u_stat, p_val = stats.mannwhitneyu(g_cpl, s_cpl, alternative="two-sided")
        test_result = {
            "test": "Mann-Whitney U (two-sided)",
            "u_statistic": round(float(u_stat), 2),
            "p_value": round(float(p_val), 4),
            "statistically_significant_0_05": bool(p_val < 0.05),
            "note": (
                "Sample covers 3 drawn games (118 plies per player). "
                "Moves within the same game are not strictly independent."
            ),
        }
    else:
        test_result = {}

    return {"players": players, "comparison_test": test_result}


def phase_breakdown(positions: pd.DataFrame) -> pd.DataFrame:
    """Summarize CPL, best-move agreement, and eval swings by game phase."""
    rows = []
    for phase in ["opening", "middlegame", "endgame"]:
        sub = positions[positions["phase"] == phase]
        if sub.empty:
            continue
        ci_low, ci_high = bootstrap_mean_ci(sub["centipawn_loss"])
        rows.append(
            {
                "phase": phase,
                "plies": int(len(sub)),
                "mean_cpl": round(float(sub["centipawn_loss"].mean()), 2),
                "ci95_low": ci_low,
                "ci95_high": ci_high,
                "median_cpl": round(float(sub["centipawn_loss"].median()), 2),
                "engine_best_pct": round(float(sub["is_engine_best"].mean() * 100), 1),
                "mean_eval_swing_cp": round(float(sub["eval_swing_cp"].mean()), 2),
                "captures": int(sub["is_capture"].sum()),
                "checks": int(sub["is_check"].sum()),
            }
        )
    return pd.DataFrame(rows)


def compute_correlations(positions: pd.DataFrame) -> list[dict[str, Any]]:
    """Compute Spearman rank correlations for key chess variables."""
    pairs = [
        ("move_number", "centipawn_loss", "Move number vs Centipawn loss"),
        ("clock_seconds", "centipawn_loss", "Remaining clock (s) vs Centipawn loss"),
        ("legal_moves", "centipawn_loss", "Legal moves available vs Centipawn loss"),
        ("abs_eval", "centipawn_loss", "Absolute evaluation vs Centipawn loss"),
        ("move_number", "wdl_white_draw", "Move number vs Stockfish draw WDL (permille)"),
    ]
    results = []
    for col_x, col_y, label in pairs:
        valid = positions[[col_x, col_y]].dropna()
        if len(valid) < 5 or valid[col_x].nunique() < 2 or valid[col_y].nunique() < 2:
            continue
        rho, p_val = stats.spearmanr(valid[col_x], valid[col_y])
        results.append(
            {
                "pair": label,
                "x": col_x,
                "y": col_y,
                "n": int(len(valid)),
                "spearman_rho": round(float(rho), 4),
                "p_value": round(float(p_val), 4),
                "significant_0_05": bool(p_val < 0.05),
            }
        )
    return results


def detect_outliers(positions: pd.DataFrame) -> pd.DataFrame:
    """Identify statistical outliers in centipawn loss using Tukey's IQR fence and top swings."""
    cpl = positions["centipawn_loss"].astype(float)
    q1 = float(cpl.quantile(0.25))
    q3 = float(cpl.quantile(0.75))
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr
    outliers = positions[positions["centipawn_loss"] > max(upper_fence, 20)].copy()
    return outliers.sort_values(["centipawn_loss", "eval_swing_cp"], ascending=False)


def game_tactical_counts(positions: pd.DataFrame) -> pd.DataFrame:
    """Per-game captures, checks, forced moves, and clock-spend summary (Section 6.A)."""
    rows = []
    for game_num, sub in positions.groupby("game_number"):
        first_clk = sub["clock_seconds"].dropna()
        rows.append(
            {
                "game_number": int(game_num),
                "plies": int(len(sub)),
                "captures": int(sub["is_capture"].sum()),
                "checks": int(sub["is_check"].sum()),
                "only_legal_moves": int(sub["only_legal_move"].sum()),
                "engine_best_moves": int(sub["is_engine_best"].sum()),
                "engine_best_pct": round(float(sub["is_engine_best"].mean() * 100), 1),
                "mean_cpl": round(float(sub["centipawn_loss"].mean()), 2),
                "accuracy_score": cpl_to_accuracy(float(sub["centipawn_loss"].mean())),
                "min_clock_s": int(first_clk.min()) if not first_clk.empty else None,
            }
        )
    return pd.DataFrame(rows)
