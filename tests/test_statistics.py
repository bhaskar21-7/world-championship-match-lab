"""Tests for the statistics module."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.statistics import _phase, build_position_table, build_critical_table


class TestPhase:
    def test_opening(self):
        fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
        assert _phase(fen, 1) == "opening"

    def test_middlegame(self):
        fen = "r1bqkb1r/pppppppp/2n2n2/8/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"
        assert _phase(fen, 15) == "middlegame"

    def test_endgame_no_queens(self):
        fen = "r3kb1r/pppppppp/2n2n2/8/4P3/5N2/PPPP1PPP/RNB1KB1R w KQkq - 0 10"
        assert _phase(fen, 30) == "endgame"


class TestBuildPositionTable:
    def test_adds_columns(self):
        rows = [
            {
                "game_number": 1,
                "ply": 1,
                "move_number": 1,
                "side_to_move": "White",
                "mover": "Sindarov",
                "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
                "fen_after": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
                "position_key_after": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3",
                "played_move": "e4",
                "played_move_uci": "e2e4",
                "engine_best_move": "e4",
                "engine_best_move_uci": "e2e4",
                "evaluation_white_cp": 20,
                "evaluation_before_white_cp": 15,
                "mate_after": None,
                "wdl_white_win": 50,
                "wdl_white_draw": 940,
                "wdl_white_loss": 10,
                "centipawn_loss": 0,
                "search_delta_cp": 0,
                "eval_swing_cp": 5,
                "is_engine_best": True,
                "is_capture": False,
                "is_check": False,
                "only_legal_move": False,
                "legal_moves": 20,
                "clock_seconds": 7190,
                "time_pressure": False,
                "repetition_count_after": 1,
            }
        ]
        df = build_position_table(rows)
        assert "critical" in df.columns
        assert "error_band" in df.columns
        assert "advantage_band" in df.columns
        assert "phase" in df.columns
        assert "abs_eval" in df.columns
        assert df.iloc[0]["error_band"] == "accurate"
        assert df.iloc[0]["phase"] == "opening"


class TestBuildCriticalTable:
    def test_returns_notable_when_no_critical(self):
        # Create positions with no critical moments
        data = {
            "game_number": [1, 1, 1],
            "ply": [1, 2, 3],
            "centipawn_loss": [5, 10, 8],
            "eval_swing_cp": [10, 15, 12],
            "critical": [False, False, False],
            "evaluation_white_cp": [20, 25, 18],
        }
        df = pd.DataFrame(data)
        result = build_critical_table(df)
        assert len(result) > 0
        assert all(result["moment_rank"] == "notable")
