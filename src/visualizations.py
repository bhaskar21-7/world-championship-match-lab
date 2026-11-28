"""Generate publication-quality figures and board diagrams from processed match data."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl_config"))

import chess
import chess.svg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import FIGURES

sns.set_theme(style="whitegrid", context="notebook")


def _save_fig(fig: plt.Figure, filename: str) -> Path:
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / filename
    fig.savefig(out, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_eval_trajectories(positions: pd.DataFrame, summary: pd.DataFrame) -> Path:
    """Plot White-perspective evaluation (cp) across moves for all three games."""
    games = sorted(positions["game_number"].unique())
    fig, axes = plt.subplots(len(games), 1, figsize=(11, 3.2 * len(games)), sharex=False)
    if len(games) == 1:
        axes = [axes]

    for ax, g in zip(axes, games):
        sub = positions[positions["game_number"] == g].sort_values("ply")
        row = summary[summary["game_number"] == g].iloc[0]
        x = sub["ply"] / 2.0
        y = sub["evaluation_white_cp"]
        ax.axhline(0, color="#555555", linestyle="--", linewidth=1)
        ax.axhspan(-40, 40, color="#e8f4f8", alpha=0.5, label="Equal band (±40 cp)")
        ax.plot(x, y, color="#1f4e79", linewidth=2, label="White-perspective eval (cp)")
        ax.fill_between(x, 0, y, where=(y >= 0), color="#4a90d9", alpha=0.25)
        ax.fill_between(x, 0, y, where=(y < 0), color="#d9534f", alpha=0.25)

        crit = sub[sub["critical"]]
        if not crit.empty:
            ax.scatter(
                crit["ply"] / 2.0,
                crit["evaluation_white_cp"],
                color="#d9534f",
                zorder=5,
                s=55,
                label="Critical / Inaccuracy (CPL ≥ 50)",
            )

        ax.set_ylim(-100, 100)
        ax.set_ylabel("Eval (cp)")
        ax.set_title(
            f"Game {g}: {row['white_short']} vs {row['black_short']} "
            f"({row['eco']} {row['opening']} — {row['result']}, {row['termination']})"
        )
        ax.legend(loc="upper right", fontsize=8)

    axes[-1].set_xlabel("Move Number")
    fig.suptitle("Stockfish 19 (Depth 16) Evaluation Trajectories — WCh 2026 Games 1–3", y=1.01, fontsize=13)
    return _save_fig(fig, "eval_trajectories.png")


def plot_wdl_trajectories(positions: pd.DataFrame) -> Path:
    """Plot Stockfish Win/Draw/Loss probabilities (permille -> %) across each game."""
    games = sorted(positions["game_number"].unique())
    fig, axes = plt.subplots(len(games), 1, figsize=(11, 3.0 * len(games)))
    if len(games) == 1:
        axes = [axes]

    for ax, g in zip(axes, games):
        sub = positions[positions["game_number"] == g].sort_values("ply")
        x = sub["ply"] / 2.0
        w = sub["wdl_white_win"] / 10.0
        d = sub["wdl_white_draw"] / 10.0
        l = sub["wdl_white_loss"] / 10.0
        ax.stackplot(
            x,
            w,
            d,
            l,
            labels=["White Win %", "Draw %", "Black Win %"],
            colors=["#5b9bd5", "#d9d9d9", "#c0504d"],
            alpha=0.85,
        )
        ax.set_ylim(0, 100)
        ax.set_ylabel("WDL (%)")
        ax.set_title(f"Game {g} — Stockfish WDL Probability Estimate")
        if g == games[0]:
            ax.legend(loc="upper right", fontsize=8)

    axes[-1].set_xlabel("Move Number")
    fig.suptitle("Stockfish WDL Probabilities Across Games 1–3", y=1.01, fontsize=13)
    return _save_fig(fig, "wdl_trajectories.png")


def plot_cpl_distribution(positions: pd.DataFrame) -> Path:
    """Plot Centipawn Loss distribution by player."""
    df = positions.copy()
    df["player"] = df["mover"].map(
        lambda name: "Gukesh" if "Gukesh" in str(name) else "Sindarov" if "Sindarov" in str(name) else str(name)
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    sns.histplot(
        data=df,
        x="centipawn_loss",
        hue="player",
        bins=20,
        multiple="dodge",
        ax=axes[0],
        palette={"Gukesh": "#2b6cb0", "Sindarov": "#c53030"},
    )
    axes[0].set_title("Centipawn Loss Histogram by Player")
    axes[0].set_xlabel("Centipawn Loss (cp)")
    axes[0].set_ylabel("Number of Plies")

    sns.boxplot(
        data=df,
        x="phase",
        y="centipawn_loss",
        hue="player",
        order=["opening", "middlegame", "endgame"],
        ax=axes[1],
        palette={"Gukesh": "#2b6cb0", "Sindarov": "#c53030"},
    )
    axes[1].set_title("Centipawn Loss by Game Phase & Player")
    axes[1].set_xlabel("Game Phase")
    axes[1].set_ylabel("Centipawn Loss (cp)")

    fig.suptitle("Move Accuracy & Centipawn Loss Analysis (118 Plies per Player)", y=1.02, fontsize=13)
    return _save_fig(fig, "cpl_distribution.png")


def plot_clock_usage(positions: pd.DataFrame) -> Path:
    """Plot remaining clock time (minutes) across all three games."""
    games = sorted(positions["game_number"].unique())
    fig, axes = plt.subplots(1, len(games), figsize=(14, 4.2), sharey=True)
    if len(games) == 1:
        axes = [axes]

    for ax, g in zip(axes, games):
        sub = positions[positions["game_number"] == g].sort_values("ply")
        for side, color in [("White", "#1f77b4"), ("Black", "#d62728")]:
            s = sub[sub["side_to_move"] == side]
            if s["clock_seconds"].notna().any():
                ax.plot(
                    s["move_number"],
                    s["clock_seconds"] / 60.0,
                    label=f"{side} ({s['mover'].iloc[0].split(',')[0]})",
                    color=color,
                    linewidth=2,
                )
        ax.axhline(1.0, color="#ff7f0e", linestyle=":", linewidth=1.2, label="Time pressure (1 min)")
        ax.set_title(f"Game {g} Clock Remaining")
        ax.set_xlabel("Move Number")
        ax.legend(fontsize=8)

    axes[0].set_ylabel("Clock Remaining (minutes)")
    fig.suptitle("Clock Management Across WCh 2026 Games 1–3", y=1.02, fontsize=13)
    return _save_fig(fig, "clock_usage.png")


def save_critical_board_svgs(critical: pd.DataFrame, validation: list[dict]) -> list[Path]:
    """Save SVG diagrams for critical/notable moments and final positions."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for _, row in critical.iterrows():
        board = chess.Board(row["fen"])
        move = chess.Move.from_uci(row["played_move_uci"])
        best = chess.Move.from_uci(row["engine_best_move_uci"]) if row["engine_best_move_uci"] else None
        arrows = [chess.svg.Arrow(move.from_square, move.to_square, color="#d9534f88")]
        if best and best != move:
            arrows.append(chess.svg.Arrow(best.from_square, best.to_square, color="#2ca02c88"))
        svg_text = chess.svg.board(board, arrows=arrows, size=420)
        out = FIGURES / f"critical_game_{int(row['game_number'])}_ply_{int(row['ply'])}.svg"
        out.write_text(svg_text, encoding="utf-8")
        saved.append(out)

    for report in validation:
        board = chess.Board(report["termination_detail"]["final_fen"])
        svg_text = chess.svg.board(board, size=420)
        out = FIGURES / f"final_game_{report['game_number']}.svg"
        out.write_text(svg_text, encoding="utf-8")
        saved.append(out)

    return saved


def generate_all_figures(
    positions: pd.DataFrame,
    summary: pd.DataFrame,
    critical: pd.DataFrame,
    validation: list[dict],
) -> list[Path]:
    """Generate all charts and SVG board diagrams."""
    paths = [
        plot_eval_trajectories(positions, summary),
        plot_wdl_trajectories(positions),
        plot_cpl_distribution(positions),
        plot_clock_usage(positions),
    ]
    paths.extend(save_critical_board_svgs(critical, validation))
    return paths
