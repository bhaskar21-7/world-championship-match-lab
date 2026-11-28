"""Tests for PGN validation module."""

import sys
from pathlib import Path

import chess
import chess.pgn
import io
import pytest

# Ensure src is importable
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pgn_validation import (
    read_games,
    short_name,
    position_key,
    clock_seconds,
    classify_termination,
    material_counts,
    material_phrase,
    opposite_colored_bishops,
    repetition_events,
    load_twic_games,
    validate_games,
)


class TestShortName:
    def test_gukesh(self):
        assert short_name("Gukesh, D") == "Gukesh"

    def test_sindarov(self):
        assert short_name("Sindarov, Javokhir") == "Sindarov"

    def test_other(self):
        assert short_name("Carlsen, Magnus") == "Carlsen, Magnus"


class TestClockSeconds:
    def test_full_clock(self):
        assert clock_seconds("[%clk 1:59:50]") == 7190

    def test_minutes_only(self):
        assert clock_seconds("[%clk 0:05:30]") == 330

    def test_no_clock(self):
        assert clock_seconds("some comment") is None

    def test_empty(self):
        assert clock_seconds("") is None


class TestPositionKey:
    def test_starting_position(self):
        board = chess.Board()
        key = position_key(board)
        assert "rnbqkbnr" in key
        assert "w" in key  # White to move

    def test_different_after_move(self):
        board1 = chess.Board()
        board2 = chess.Board()
        board2.push_san("e4")
        assert position_key(board1) != position_key(board2)


class TestClassifyTermination:
    def test_checkmate(self):
        board = chess.Board("rnbqkbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 0 3")
        # This is not checkmate, it's a check. Let's use a real checkmate:
        board = chess.Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
        result = classify_termination(board, "0-1")
        # Actually need a true checkmate position
        board = chess.Board("r1bqkbnr/pppp1Qpp/2n5/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4")
        result = classify_termination(board, "1-0")
        assert result["mechanism"] == "checkmate"
        assert result["checkmate"] is True

    def test_stalemate(self):
        # Black king on a8, White king on b6, White queen on c7 -> stalemate (Black to move)
        board = chess.Board("k7/2Q5/1K6/8/8/8/8/8 b - - 0 1")
        result = classify_termination(board, "1/2-1/2")
        assert result["mechanism"] == "stalemate"
        assert result["stalemate"] is True

    def test_agreement(self):
        board = chess.Board()  # starting position
        result = classify_termination(board, "1/2-1/2")
        assert result["mechanism"] == "agreement"

    def test_resignation(self):
        board = chess.Board()
        result = classify_termination(board, "1-0")
        assert result["mechanism"] == "resignation or adjudication"


class TestMaterialCounts:
    def test_starting_position(self):
        board = chess.Board()
        counts = material_counts(board)
        assert counts["white"]["P"] == 8
        assert counts["white"]["R"] == 2
        assert counts["white"]["K"] == 1
        assert counts["black"]["Q"] == 1

    def test_empty_except_kings(self):
        board = chess.Board("4k3/8/8/8/8/8/8/4K3 w - - 0 1")
        counts = material_counts(board)
        assert counts["white"] == {"K": 1}
        assert counts["black"] == {"K": 1}


class TestMaterialPhrase:
    def test_starting_position(self):
        board = chess.Board()
        phrase = material_phrase(board)
        assert "White has" in phrase
        assert "Black has" in phrase
        assert "8 pawns" in phrase

    def test_bare_kings(self):
        board = chess.Board("4k3/8/8/8/8/8/8/4K3 w - - 0 1")
        phrase = material_phrase(board)
        assert "1 king" in phrase


class TestOppositeColoredBishops:
    def test_true_case(self):
        # White bishop on light square (c1 is dark, so use d3 = light), Black bishop on dark
        board = chess.Board("4k3/8/8/8/8/3B4/8/2b1K3 w - - 0 1")
        # d3 file=3 rank=2 -> (3+2)%2 = 1 (dark)
        # c1 file=2 rank=0 -> (2+0)%2 = 0 (light)
        # So these ARE opposite colored
        assert opposite_colored_bishops(board) is True

    def test_same_color(self):
        # Both on light squares
        board = chess.Board("4k3/8/8/8/8/3B4/8/3bK3 w - - 0 1")
        # d3: (3+2)%2=1, d1: (3+0)%2=1 -> same color
        assert opposite_colored_bishops(board) is False

    def test_not_applicable_with_queens(self):
        board = chess.Board("4k3/8/8/8/8/3B4/8/2bQK3 w - - 0 1")
        assert opposite_colored_bishops(board) is False


class TestLoadAndValidate:
    def test_loads_three_games(self):
        games = load_twic_games()
        assert len(games) == 3

    def test_validation_passes(self):
        games = load_twic_games()
        reports = validate_games(games)
        assert len(reports) == 3
        for report in reports:
            assert report["verified"] is True, f"Game {report['game_number']} failed validation: {report['checks']}"

    def test_game_1_is_ruy_lopez(self):
        games = load_twic_games()
        reports = validate_games(games)
        assert reports[0]["eco"] == "C67"
        assert "Ruy Lopez" in reports[0]["opening"]

    def test_game_2_is_queens_bishop(self):
        games = load_twic_games()
        reports = validate_games(games)
        assert reports[1]["eco"] == "D02"

    def test_all_draws(self):
        games = load_twic_games()
        reports = validate_games(games)
        for report in reports:
            assert report["result"] == "1/2-1/2"
