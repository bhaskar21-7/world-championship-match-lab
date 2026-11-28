"""Tests for the metrics module."""

import pytest
from src.metrics import (
    mate_to_cp,
    loss_for_mover,
    error_band,
    advantage_band,
    side_favored,
    format_eval,
)


class TestMateToCP:
    def test_mate_in_1_white(self):
        # Mate in 1 for White = very high positive
        assert mate_to_cp(1) == 9999

    def test_mate_in_1_black(self):
        assert mate_to_cp(-1) == -9999

    def test_mate_in_5_white(self):
        assert mate_to_cp(5) == 9995

    def test_mate_in_5_black(self):
        assert mate_to_cp(-5) == -9995

    def test_closer_mate_is_larger(self):
        assert abs(mate_to_cp(1)) > abs(mate_to_cp(5))
        assert abs(mate_to_cp(3)) > abs(mate_to_cp(10))

    def test_mate_zero_raises(self):
        with pytest.raises(ValueError, match="cannot be 0"):
            mate_to_cp(0)

    def test_mate_large_distance(self):
        result = mate_to_cp(100)
        assert result == 9900
        assert result > 0

    def test_sign_convention(self):
        # Positive mate = White mating
        assert mate_to_cp(3) > 0
        # Negative mate = Black mating
        assert mate_to_cp(-3) < 0


class TestLossForMover:
    def test_white_moves_keeps_eval(self):
        # Eval stays at +50 — no loss
        assert loss_for_mover(50, 50, white_moved=True) == 0

    def test_white_moves_loses_eval(self):
        # Eval drops from +100 to +20 after White moves
        assert loss_for_mover(100, 20, white_moved=True) == 80

    def test_white_moves_improves_eval(self):
        # Eval rises — search wobble, treated as 0
        assert loss_for_mover(50, 70, white_moved=True) == 0

    def test_black_moves_keeps_eval(self):
        assert loss_for_mover(-50, -50, white_moved=False) == 0

    def test_black_moves_loses_eval(self):
        # Black wants eval to go down; eval rises from -100 to +20
        assert loss_for_mover(-100, 20, white_moved=False) == 120

    def test_black_moves_improves(self):
        # Eval drops further — good for Black, 0 loss
        assert loss_for_mover(50, -20, white_moved=False) == 0

    def test_equal_position_no_loss(self):
        assert loss_for_mover(0, 0, white_moved=True) == 0
        assert loss_for_mover(0, 0, white_moved=False) == 0


class TestErrorBand:
    def test_accurate(self):
        assert error_band(0) == "accurate"
        assert error_band(10) == "accurate"
        assert error_band(49) == "accurate"

    def test_inaccuracy(self):
        assert error_band(50) == "inaccuracy"
        assert error_band(99) == "inaccuracy"

    def test_mistake(self):
        assert error_band(100) == "mistake"
        assert error_band(299) == "mistake"

    def test_blunder(self):
        assert error_band(300) == "blunder"
        assert error_band(1000) == "blunder"


class TestAdvantageBand:
    def test_equal(self):
        assert advantage_band(0) == "equal"
        assert advantage_band(39) == "equal"
        assert advantage_band(-39) == "equal"

    def test_small_preference(self):
        assert advantage_band(50) == "small preference"
        assert advantage_band(-80) == "small preference"

    def test_noticeable(self):
        # NOTICEABLE_CP=200, SUBSTANTIAL_CP=350 in config
        assert advantage_band(150) == "noticeable advantage"
        assert advantage_band(-150) == "noticeable advantage"

    def test_substantial(self):
        assert advantage_band(250) == "substantial advantage"
        assert advantage_band(-300) == "substantial advantage"

    def test_winning(self):
        assert advantage_band(1000) == "winning evaluation"
        assert advantage_band(-5000) == "winning evaluation"


class TestSideFavored:
    def test_equal(self):
        assert side_favored(0) == "neither side"

    def test_white_favored(self):
        assert side_favored(100) == "White"

    def test_black_favored(self):
        assert side_favored(-100) == "Black"


class TestFormatEval:
    def test_positive(self):
        result = format_eval(50)
        assert "+0.50" in result
        assert "+50 cp" in result

    def test_negative(self):
        result = format_eval(-100)
        assert "-1.00" in result
        assert "-100 cp" in result

    def test_zero(self):
        result = format_eval(0)
        assert "0.00" in result
