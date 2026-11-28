"""Interactive Streamlit Dashboard — World Championship Match Lab (2026)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import chess
import chess.svg
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import DATA_PROCESSED
from src.explanations import (
    explain_accuracy,
    explain_chances,
    explain_moment,
    explain_repetition,
    explain_time,
    game_narrative,
)
from src.metrics import format_eval

st.set_page_config(
    page_title="World Championship Match Lab 2026",
    page_icon="♟️",
    layout="wide",
)


@st.cache_data
def load_data() -> dict:
    positions = pd.read_csv(DATA_PROCESSED / "positions.csv")
    summary = pd.read_csv(DATA_PROCESSED / "game_summary.csv")
    critical = pd.read_csv(DATA_PROCESSED / "critical_moments.csv")
    repetitions = pd.read_csv(DATA_PROCESSED / "repetitions.csv")
    player_totals = pd.read_csv(DATA_PROCESSED / "player_totals.csv")
    phase_df = pd.read_csv(DATA_PROCESSED / "phase_breakdown.csv")
    tactical_df = pd.read_csv(DATA_PROCESSED / "game_tactical_counts.csv")
    outliers_df = pd.read_csv(DATA_PROCESSED / "cpl_outliers.csv")
    validation = json.loads((DATA_PROCESSED / "validation.json").read_text(encoding="utf-8"))
    stats_json = json.loads((DATA_PROCESSED / "statistical_findings.json").read_text(encoding="utf-8"))
    engine_meta = json.loads((DATA_PROCESSED / "engine_settings.json").read_text(encoding="utf-8"))
    return {
        "positions": positions,
        "summary": summary,
        "critical": critical,
        "repetitions": repetitions,
        "player_totals": player_totals,
        "phase_df": phase_df,
        "tactical_df": tactical_df,
        "outliers_df": outliers_df,
        "validation": validation,
        "stats_json": stats_json,
        "engine_meta": engine_meta,
    }


def _fmt_clock(sec: float | int | None) -> str:
    if sec is None or pd.isna(sec):
        return "N/A"
    s = int(sec)
    h, rem = divmod(s, 3600)
    m, sec_rem = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec_rem:02d}"


def main() -> None:
    if not (DATA_PROCESSED / "positions.csv").exists():
        st.error("Processed data not found. Run `python run_pipeline.py` first.")
        return

    data = load_data()
    positions: pd.DataFrame = data["positions"]
    summary: pd.DataFrame = data["summary"]
    critical: pd.DataFrame = data["critical"]
    repetitions: pd.DataFrame = data["repetitions"]
    player_totals: pd.DataFrame = data["player_totals"]
    phase_df: pd.DataFrame = data["phase_df"]
    tactical_df: pd.DataFrame = data["tactical_df"]
    validation: list[dict] = data["validation"]
    stats_json: dict = data["stats_json"]
    engine_meta: dict = data["engine_meta"]

    st.title("♟️ World Championship Match Lab — 2026 (Sindarov vs. Gukesh)")
    st.caption(
        f"Engine: {engine_meta.get('version', 'Stockfish')} | Depth: {engine_meta.get('depth')} | "
        f"Threads: {engine_meta.get('threads')} | Hash: {engine_meta.get('hash_mb')} MB | "
        f"Half-moves (plies) analysed: {len(positions)}"
    )

    with st.expander("📖 Glossary of Chess & Statistical Terms (click to expand)"):
        st.markdown(
            """
            - **Centipawn (cp):** 1/100th of a pawn. `+100 cp` (`+1.00`) means White has an advantage equivalent to roughly one pawn; `-100 cp` favours Black.
            - **Centipawn Loss (CPL):** How many centipawns a player's move lost compared to Stockfish's top choice (`0 cp` = matched or equalled the engine's best move). Lower is better.
            - **Half-move (Ply):** A single turn by one player (White's move = 1 ply, Black's reply = 1 ply; 1 full move = 2 plies).
            - **Win / Draw / Loss (WDL):** Stockfish's estimated probability (in `%` or permille `‰`, i.e. out of 1,000) that a position ends in a White Win, Draw, or Black Win.
            - **ECO Code:** *Encyclopaedia of Chess Openings* classification code (e.g., `C67` = Ruy Lopez Berlin Defence, `D02` = Queen's Pawn / London System).
            - **Confidence Interval (95% CI):** Range within which the true average Centipawn Loss is estimated to fall with 95% confidence (computed via 2,000 bootstrap resamples).
            - **Interquartile Range (IQR):** Spread of the middle 50% of values (75th percentile minus 25th percentile).
            """
        )

    tabs = st.tabs(
        [
            "1. Championship Overview",
            "2. Game Explorer & Replay",
            "3. Critical Moments",
            "4. Player Comparison",
            "5. Draw Analysis",
            "6. Statistical Findings",
        ]
    )

    # =========================================================================
    # TAB 1: Championship Overview
    # =========================================================================
    with tabs[0]:
        st.subheader("2026 FIDE World Chess Championship — Geneva, Switzerland")
        overall = stats_json["overall_cpl"]
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Games Analysed", f"{len(summary)}")
        c2.metric("Match Score", "1.5 – 1.5")
        c3.metric("Mean Centipawn Loss (95% CI)", f"{overall['mean_cpl']} cp", f"[{overall['mean_cpl_ci95_low']}, {overall['mean_cpl_ci95_high']}]")
        c4.metric("Engine Best-Move %", f"{overall['engine_best_agreement_pct']}%")
        c5.metric("Blunders / Mistakes", "0 / 0", f"{int((positions['error_band'] == 'inaccuracy').sum())} inaccuracy")

        st.markdown("### Game Summary")
        disp_cols = [
            "game_number", "date", "white_short", "black_short", "eco", "opening",
            "moves", "result", "termination", "mean_cpl_white", "mean_cpl_black",
            "mean_wdl_draw_permille",
        ]
        st.dataframe(summary[disp_cols], width="stretch", hide_index=True)

        st.markdown("### Tactical & Precision Counts per Game")
        st.dataframe(tactical_df, width="stretch", hide_index=True)

    # =========================================================================
    # TAB 2: Game Explorer & Synchronized Replay
    # =========================================================================
    with tabs[1]:
        game_options = {
            f"Game {int(r['game_number'])}: {r['white_short']} vs {r['black_short']} ({r['eco']} {r['opening']}, {r['moves']} moves)": int(r["game_number"])
            for _, r in summary.iterrows()
        }
        selected_label = st.selectbox("Select Game", list(game_options.keys()))
        game_num = game_options[selected_label]
        g_pos = positions[positions["game_number"] == game_num].sort_values("ply").reset_index(drop=True)
        g_sum = summary[summary["game_number"] == game_num].iloc[0]
        g_val = [v for v in validation if v["game_number"] == game_num][0]

        max_ply = int(g_pos["ply"].max())
        slider_key = f"slider_{game_num}"
        if slider_key not in st.session_state:
            st.session_state[slider_key] = 1

        def _set_ply(new_ply: int, key: str = slider_key) -> None:
            st.session_state[key] = new_ply

        # Navigation buttons using on_click callbacks bound directly to slider_key
        b1, b2, b3, b4, b5 = st.columns([1, 1, 1, 1, 2])
        b1.button("⏮ Start", key=f"start_{game_num}", on_click=_set_ply, args=(1,))
        b2.button("◀ Prev", key=f"prev_{game_num}", on_click=_set_ply, args=(max(1, st.session_state[slider_key] - 1),))
        b3.button("Next ▶", key=f"next_{game_num}", on_click=_set_ply, args=(min(max_ply, st.session_state[slider_key] + 1),))
        b4.button("⏭ End", key=f"end_{game_num}", on_click=_set_ply, args=(max_ply,))

        g_crit = critical[critical["game_number"] == game_num]
        if not g_crit.empty:
            crit_ply = int(g_crit.iloc[0]["ply"])
            b5.button(
                f"🎯 Jump to Key Moment (Half-move {crit_ply})",
                key=f"crit_{game_num}",
                on_click=_set_ply,
                args=(crit_ply,),
            )

        current_ply = st.slider(
            "Half-move (Ply)",
            min_value=1,
            max_value=max_ply,
            key=slider_key,
        )

        cur_row = g_pos[g_pos["ply"] == current_ply].iloc[0]

        col_board, col_info = st.columns([1.05, 1.35])
        with col_board:
            board = chess.Board(cur_row["fen_after"])
            last_move = chess.Move.from_uci(cur_row["played_move_uci"])
            arrows = []
            if cur_row["engine_best_move_uci"] and cur_row["engine_best_move_uci"] != cur_row["played_move_uci"]:
                best_m = chess.Move.from_uci(cur_row["engine_best_move_uci"])
                arrows.append(chess.svg.Arrow(best_m.from_square, best_m.to_square, color="#2ca02c88"))
            svg_html = chess.svg.board(board, lastmove=last_move, arrows=arrows, size=430)
            components.html(f"<div style='display:flex;justify-content:center;'>{svg_html}</div>", height=450)
            st.caption("Green arrow (when shown) = Stockfish best move in the prior position.")

        with col_info:
            move_prefix = f"{int(cur_row['move_number'])}." if cur_row["side_to_move"] == "White" else f"{int(cur_row['move_number'])}..."
            st.markdown(f"#### Move {move_prefix} {cur_row['played_move']} ({cur_row['mover']})")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Eval After", format_eval(int(cur_row["evaluation_white_cp"])))
            m2.metric("Centipawn Loss", f"{int(cur_row['centipawn_loss'])} cp")
            m3.metric("Engine Best", cur_row["engine_best_move"])
            m4.metric("Clock Left", _fmt_clock(cur_row["clock_seconds"]))

            st.info(
                f"**Move Quality:** `{cur_row['error_band']}` | "
                f"**Position Band:** `{cur_row['advantage_band']}` | "
                f"**Phase:** `{cur_row['phase']}` | "
                f"**Win / Draw / Loss (WDL %):** {cur_row['wdl_white_win']/10:.1f}% / {cur_row['wdl_white_draw']/10:.1f}% / {cur_row['wdl_white_loss']/10:.1f}%"
            )

            # Synchronized Evaluation Graph
            fig_eval = go.Figure()
            fig_eval.add_trace(
                go.Scatter(
                    x=g_pos["ply"],
                    y=g_pos["evaluation_white_cp"],
                    mode="lines",
                    name="Eval (White cp)",
                    line=dict(color="#1f4e79", width=2.5),
                    fill="tozeroy",
                    fillcolor="rgba(74, 144, 217, 0.2)",
                )
            )
            fig_eval.add_vline(x=current_ply, line_width=2, line_dash="dash", line_color="#d9534f")
            fig_eval.add_hline(y=0, line_width=1, line_color="#666")
            fig_eval.update_layout(
                title="Synchronized Evaluation Trajectory (White Perspective, Centipawns)",
                xaxis_title="Half-move (Ply)",
                yaxis_title="Centipawns (cp)",
                yaxis_range=[-100, 100],
                height=280,
                margin=dict(l=30, r=20, t=40, b=30),
            )
            st.plotly_chart(fig_eval, width="stretch")

            # Synchronized WDL Graph
            fig_wdl = go.Figure()
            fig_wdl.add_trace(go.Scatter(x=g_pos["ply"], y=g_pos["wdl_white_win"] / 10.0, stackgroup="one", name="White Win %", line=dict(color="#5b9bd5")))
            fig_wdl.add_trace(go.Scatter(x=g_pos["ply"], y=g_pos["wdl_white_draw"] / 10.0, stackgroup="one", name="Draw %", line=dict(color="#bfbfbf")))
            fig_wdl.add_trace(go.Scatter(x=g_pos["ply"], y=g_pos["wdl_white_loss"] / 10.0, stackgroup="one", name="Black Win %", line=dict(color="#c0504d")))
            fig_wdl.add_vline(x=current_ply, line_width=2, line_dash="dash", line_color="#111")
            fig_wdl.update_layout(
                title="Stockfish Win / Draw / Loss (WDL) Probabilities (%)",
                xaxis_title="Half-move (Ply)",
                yaxis_title="Probability %",
                yaxis_range=[0, 100],
                height=240,
                margin=dict(l=30, r=20, t=40, b=30),
            )
            st.plotly_chart(fig_wdl, width="stretch")

        st.markdown("### Game Narrative")
        st.write(game_narrative(g_val, g_sum, positions))

        with st.expander("View Full Move-by-Move Table"):
            st.dataframe(
                g_pos[
                    [
                        "ply", "move_number", "side_to_move", "played_move", "engine_best_move",
                        "evaluation_before_white_cp", "evaluation_white_cp", "centipawn_loss",
                        "error_band", "phase", "clock_seconds",
                    ]
                ],
                width="stretch",
                hide_index=True,
            )

    # =========================================================================
    # TAB 3: Critical Moments
    # =========================================================================
    with tabs[2]:
        st.subheader("Critical & Notable Moments Across Games 1–3")
        st.write(
            "A move is flagged as **critical** when `Centipawn Loss (CPL) ≥ 50 cp` or `|evaluation swing| ≥ 80 cp`. "
            "In quiet games where no move crosses these thresholds, the largest shift is marked as **notable**."
        )
        for _, row in critical.iterrows():
            with st.container(border=True):
                c_left, c_right = st.columns([1, 2])
                with c_left:
                    board = chess.Board(row["fen"])
                    played_m = chess.Move.from_uci(row["played_move_uci"])
                    arrows = [chess.svg.Arrow(played_m.from_square, played_m.to_square, color="#d9534f88")]
                    if row["engine_best_move_uci"] and row["engine_best_move_uci"] != row["played_move_uci"]:
                        best_m = chess.Move.from_uci(row["engine_best_move_uci"])
                        arrows.append(chess.svg.Arrow(best_m.from_square, best_m.to_square, color="#2ca02c88"))
                    svg_html = chess.svg.board(board, arrows=arrows, size=300)
                    components.html(f"<div>{svg_html}</div>", height=320)
                with c_right:
                    st.markdown(
                        f"#### Game {int(row['game_number'])}, Move {int(row['move_number'])} "
                        f"({row['side_to_move']}) — `{row['moment_rank'].upper()}`"
                    )
                    st.markdown(
                        f"- **Played:** `{row['played_move']}` | **Best:** `{row['engine_best_move']}`\n"
                        f"- **Eval:** {format_eval(int(row['evaluation_before_white_cp']))} → {format_eval(int(row['evaluation_white_cp']))}\n"
                        f"- **CPL:** `{int(row['centipawn_loss'])} cp` | **Classification:** `{row['error_band']}`"
                    )
                    st.write(explain_moment(row))

    # =========================================================================
    # TAB 4: Player Comparison
    # =========================================================================
    with tabs[3]:
        st.subheader("Player Performance Comparison: Sindarov vs. Gukesh")
        st.dataframe(player_totals, width="stretch", hide_index=True)

        p_comp = stats_json["player_comparison"]
        p_df = pd.DataFrame(p_comp["players"]).T.reset_index().rename(columns={"index": "Player"})
        st.markdown("### Detailed Accuracy & Confidence Intervals (95% CI)")
        st.dataframe(p_df, width="stretch", hide_index=True)

        test_res = p_comp["comparison_test"]
        st.info(
            f"**{test_res['test']}:** U = `{test_res['u_statistic']}`, p = `{test_res['p_value']}` "
            f"(Significant at α=0.05? `{test_res['statistically_significant_0_05']}`). {test_res['note']}"
        )

        st.markdown("### Accuracy Formula & Limitations")
        st.latex(r"\text{Accuracy}(\text{CPL}) = \text{clamp}_{[0,100]}\!\left(103.1668 \cdot e^{-0.04354 \cdot \text{CPL}} - 3.1669\right)")
        st.caption(
            "This formula is a transparent, project-specific transformation of Stockfish 19 (depth 16) centipawn loss. "
            "It is not an official FIDE or Chess.com CAPS rating, and CPL values are not strictly comparable across sharp tactical vs. quiet endgame positions."
        )

    # =========================================================================
    # TAB 5: Draw Analysis
    # =========================================================================
    with tabs[4]:
        st.subheader("Draw Investigation: Terminations, Repetitions & Strategic Context")
        for report in validation:
            g = report["game_number"]
            g_sum = summary[summary["game_number"] == g].iloc[0]
            with st.container(border=True):
                c1, c2 = st.columns([1, 2])
                with c1:
                    board = chess.Board(report["termination_detail"]["final_fen"])
                    components.html(chess.svg.board(board, size=290), height=310)
                with c2:
                    st.markdown(f"#### Game {g}: {report['white_short']} vs {report['black_short']} (`{report['termination']}`)")
                    st.write(explain_repetition(report, positions))
                    st.write(explain_chances(report, g_sum))
                    st.write(explain_time(report, positions))
                    st.caption(f"Final material: {report['final_material']}")

        st.markdown("### All Repeated Positions Detected")
        st.dataframe(repetitions[["game_number", "occurrences", "plies", "moves", "produced_by_checks"]], width="stretch", hide_index=True)

    # =========================================================================
    # TAB 6: Statistical Findings
    # =========================================================================
    with tabs[5]:
        st.subheader("Statistical Analysis: Phases, Correlations & Outliers")
        st.markdown("### Game Phase Breakdown")
        st.dataframe(phase_df, width="stretch", hide_index=True)

        st.markdown("### Spearman Rank Correlations")
        st.dataframe(pd.DataFrame(stats_json["correlations"]), width="stretch", hide_index=True)

        st.markdown("### Centipawn Loss (CPL) Outliers (Tukey Interquartile Range Fence, ≥ 20 cp)")
        st.dataframe(
            data["outliers_df"][
                ["game_number", "move_number", "side_to_move", "played_move", "engine_best_move", "centipawn_loss", "phase"]
            ],
            width="stretch",
            hide_index=True,
        )


if __name__ == "__main__":
    main()
