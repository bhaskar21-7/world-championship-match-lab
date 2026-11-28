"""Pure evaluation helpers. Scores in this project are from White's point of view."""

from __future__ import annotations

from src.config import (
    CPL_BLUNDER,
    CPL_INACCURACY,
    CPL_MISTAKE,
    EQUAL_CP,
    NOTICEABLE_CP,
    SMALL_EDGE_CP,
    SUBSTANTIAL_CP,
)


def mate_to_cp(mate: int) -> int:
    """Convert a mate distance into a large centipawn-style score.

    Mate in 1 is larger than mate in 5, and both dwarf ordinary centipawn
    scores. The sign follows White: positive if White is mating.
    """
    if mate == 0:
        raise ValueError("mate distance cannot be 0")
    sign = 1 if mate > 0 else -1
    return sign * (10000 - min(abs(mate), 9999))


def loss_for_mover(eval_before_white: int, eval_after_white: int, white_moved: bool) -> int:
    """Centipawn loss of the move that was just played.

    ``eval_before_white`` is the engine's evaluation of the position before the
    move, already expressed from White's side. It is the score of the engine's
    best line, not of the move that was played.

    White is trying to keep that score high. Black is trying to pull it down.
    A second search can be a few centipawns more optimistic than the first, so
    a negative raw loss is treated as zero: the move was at least as good as
    the first search claimed.
    """
    if white_moved:
        raw = eval_before_white - eval_after_white
    else:
        raw = eval_after_white - eval_before_white
    return max(0, int(raw))


def error_band(cpl: int) -> str:
    if cpl >= CPL_BLUNDER:
        return "blunder"
    if cpl >= CPL_MISTAKE:
        return "mistake"
    if cpl >= CPL_INACCURACY:
        return "inaccuracy"
    return "accurate"


def advantage_band(eval_white_cp: int) -> str:
    """Describe a White-perspective score without calling a small plus 'winning'."""
    magnitude = abs(eval_white_cp)
    if magnitude < EQUAL_CP:
        return "equal"
    if magnitude < SMALL_EDGE_CP:
        return "small preference"
    if magnitude < NOTICEABLE_CP:
        return "noticeable advantage"
    if magnitude < SUBSTANTIAL_CP:
        return "substantial advantage"
    return "winning evaluation"


def side_favored(eval_white_cp: int) -> str:
    band = advantage_band(eval_white_cp)
    if band == "equal":
        return "neither side"
    if eval_white_cp > 0:
        return "White"
    return "Black"


def format_eval(cp: int) -> str:
    sign = "+" if cp > 0 else ""
    pawns = cp / 100
    return f"{sign}{pawns:.2f} ({cp:+d} cp)"
