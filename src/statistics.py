"""Descriptive summaries of the three games. No hypothesis tests."""

from __future__ import annotations

import chess
import pandas as pd

from src.config import CRITICAL_CPL, CRITICAL_SWING, NOTICEABLE_CP
from src.metrics import advantage_band, error_band


def _phase(fen: str, move_number: int) -> str:
    board = chess.Board(fen)
    queens = any(piece.piece_type == chess.QUEEN for piece in board.piece_map().values())
    if not queens:
        return "endgame"
    if move_number <= 12:
        return "opening"
    return "middlegame"


def build_position_table(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    frame["critical"] = (frame["centipawn_loss"] >= CRITICAL_CPL) | (frame["eval_swing_cp"] >= CRITICAL_SWING)
    frame["error_band"] = frame["centipawn_loss"].map(error_band)
    frame["advantage_band"] = frame["evaluation_white_cp"].map(advantage_band)
    frame["phase"] = [
        _phase(fen, move) for fen, move in zip(frame["fen_after"], frame["move_number"])
    ]
    frame["abs_eval"] = frame["evaluation_white_cp"].abs()
    return frame


def _player_block(positions: pd.DataFrame, side: str) -> dict:
    subset = positions[positions["side_to_move"] == side]
    if subset.empty:
        return {
            f"moves_{side.lower()}": 0,
            f"mean_cpl_{side.lower()}": None,
            f"median_cpl_{side.lower()}": None,
            f"inaccuracies_{side.lower()}": 0,
            f"mistakes_{side.lower()}": 0,
            f"blunders_{side.lower()}": 0,
        }
    return {
        f"moves_{side.lower()}": int(len(subset)),
        f"mean_cpl_{side.lower()}": round(float(subset["centipawn_loss"].mean()), 2),
        f"median_cpl_{side.lower()}": round(float(subset["centipawn_loss"].median()), 2),
        f"inaccuracies_{side.lower()}": int((subset["error_band"] == "inaccuracy").sum()),
        f"mistakes_{side.lower()}": int((subset["error_band"] == "mistake").sum()),
        f"blunders_{side.lower()}": int((subset["error_band"] == "blunder").sum()),
    }


def build_game_summary(positions: pd.DataFrame, validation: list[dict], clocks: list[dict]) -> pd.DataFrame:
    rows = []
    for report, clock in zip(validation, clocks):
        subset = positions[positions["game_number"] == report["game_number"]]
        evals = subset["evaluation_white_cp"]
        repeated = [item for item in report["repetitions"] if item["occurrences"] >= 2]
        threefold = [item for item in report["repetitions"] if item["occurrences"] >= 3]
        row = {
            "game_number": report["game_number"],
            "date": report["date"],
            "round": report["round"],
            "white": report["white"],
            "black": report["black"],
            "white_short": report["white_short"],
            "black_short": report["black_short"],
            "result": report["result"],
            "eco": report["eco"],
            "opening": report["opening"],
            "variation": report["variation"],
            "moves": report["moves"],
            "plies": report["plies"],
            "termination": report["termination"],
            "final_fen": report["termination_detail"]["final_fen"],
            "final_material": report["final_material"],
            "opposite_colored_bishops": report["opposite_colored_bishops"],
            "perpetual_check_repetition": report["perpetual_check_repetition"],
            "repeated_positions": len(repeated),
            "threefold_positions": len(threefold),
            "final_eval_white_cp": int(evals.iloc[-1]),
            "max_eval_white_cp": int(evals.max()),
            "min_eval_white_cp": int(evals.min()),
            "mean_eval_white_cp": round(float(evals.mean()), 2),
            "eval_volatility_cp": round(float(evals.std(ddof=0)), 2),
            "critical_moments": int(subset["critical"].sum()),
            "meaningful_advantage_positions": int((subset["abs_eval"] >= NOTICEABLE_CP).sum()),
            "equal_positions": int((subset["advantage_band"] == "equal").sum()),
            "clocks_available": bool(clock["clocks_matched"]),
            "time_pressure_moves": int(subset["time_pressure"].sum()),
            "minimum_clock_seconds": None if subset["clock_seconds"].dropna().empty else int(subset["clock_seconds"].min()),
        }
        if subset["wdl_white_draw"].notna().any():
            row["mean_wdl_draw_permille"] = round(float(subset["wdl_white_draw"].mean()), 1)
            row["positions_draw_wdl_over_80"] = int((subset["wdl_white_draw"] >= 800).sum())
        else:
            row["mean_wdl_draw_permille"] = None
            row["positions_draw_wdl_over_80"] = None
        row.update(_player_block(subset, "White"))
        row.update(_player_block(subset, "Black"))
        rows.append(row)
    return pd.DataFrame(rows)


def build_critical_table(positions: pd.DataFrame) -> pd.DataFrame:
    flagged = positions[positions["critical"]].copy()
    if flagged.empty:
        # Keep the biggest shift in each game visible, and label it as notable
        # rather than critical. A flat game should look flat.
        flagged = (
            positions.sort_values(["game_number", "eval_swing_cp"], ascending=[True, False])
            .groupby("game_number", as_index=False)
            .head(2)
            .copy()
        )
        flagged["critical"] = False
        flagged["moment_rank"] = "notable"
    else:
        flagged["moment_rank"] = "critical"
        extras = []
        for game_number, subset in positions.groupby("game_number"):
            if subset["critical"].any():
                continue
            top = subset.sort_values("eval_swing_cp", ascending=False).head(1).copy()
            top["moment_rank"] = "notable"
            extras.append(top)
        if extras:
            flagged = pd.concat([flagged, *extras], ignore_index=True)
    flagged = flagged.sort_values(["game_number", "eval_swing_cp"], ascending=[True, False])
    return flagged


def build_repetition_table(validation: list[dict]) -> pd.DataFrame:
    rows = []
    for report in validation:
        for event in report["repetitions"]:
            rows.append(
                {
                    "game_number": report["game_number"],
                    "occurrences": event["occurrences"],
                    "plies": " ".join(str(ply) for ply in event["plies"]),
                    "moves": " ".join(event["moves"]),
                    "produced_by_checks": event["all_visits_were_checks"],
                    "fen": event["fen"],
                    "position_key": event["position_key"],
                }
            )
    return pd.DataFrame(rows)


def player_totals(positions: pd.DataFrame) -> pd.DataFrame:
    positions = positions.copy()
    positions["player"] = positions["mover"].map(
        lambda name: "Gukesh" if "Gukesh" in name else "Sindarov" if "Sindarov" in name else name
    )
    rows = []
    for player, subset in positions.groupby("player"):
        rows.append(
            {
                "player": player,
                "moves": int(len(subset)),
                "as_white": int((subset["side_to_move"] == "White").sum()),
                "as_black": int((subset["side_to_move"] == "Black").sum()),
                "mean_cpl": round(float(subset["centipawn_loss"].mean()), 2),
                "median_cpl": round(float(subset["centipawn_loss"].median()), 2),
                "inaccuracies": int((subset["error_band"] == "inaccuracy").sum()),
                "mistakes": int((subset["error_band"] == "mistake").sum()),
                "blunders": int((subset["error_band"] == "blunder").sum()),
                "major_errors": int(subset["error_band"].isin(["mistake", "blunder"]).sum()),
            }
        )
    return pd.DataFrame(rows).sort_values("player")
