"""Chess explanations built from the verified games and the engine table.

The wording stays inside what the PGN, the clocks, and the search actually show.
"""

from __future__ import annotations

import chess
import pandas as pd

from src.metrics import advantage_band, format_eval, side_favored
from src.pgn_validation import short_name


def _clock_phrase(seconds: int) -> str:
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _who(row: pd.Series) -> str:
    return short_name(str(row["mover"]))


def explain_moment(row: pd.Series) -> str:
    player = _who(row)
    played = row["played_move"]
    best = row["engine_best_move"]
    before = int(row["evaluation_before_white_cp"])
    after = int(row["evaluation_white_cp"])
    before_band = advantage_band(before)
    after_band = advantage_band(after)
    same_band = before_band == after_band and side_favored(before) == side_favored(after)

    if row["is_engine_best"]:
        choice = f"{player} played {played}, the move Stockfish also chose at this depth."
    else:
        choice = (
            f"{player} played {played}. Stockfish preferred {best} in the same position."
        )

    if row["only_legal_move"]:
        choice += " It was the only legal move."
    elif row["is_check"] and row["side_to_move"] == "White":
        choice += " The move gives check."
    elif row["is_check"]:
        choice += " The move gives check."

    change = (
        f"The White-perspective evaluation goes from {format_eval(before)} to {format_eval(after)}."
    )
    if same_band:
        meaning = (
            f"Both positions sit in the same band ({after_band}), so the move does not "
            f"hand the other player a new winning chance."
        )
    else:
        meaning = (
            f"The band changes from {before_band} ({side_favored(before)}) to "
            f"{after_band} ({side_favored(after)})."
        )
        if after_band in ("equal", "small preference") and before_band in ("equal", "small preference"):
            meaning += " That is a shift inside a still-level position, not a missed win."
        elif advantage_band(after) == "winning evaluation" or advantage_band(before) == "winning evaluation":
            meaning += " This is one of the few moments where the engine's winning assessment actually changes."
        else:
            meaning += " The engine sees a different amount of pressure, not a forced win by itself."

    rank = row.get("moment_rank", "critical")
    if rank == "notable" and not row["critical"]:
        meaning += " It is marked because it is one of the larger shifts in a quiet game, not because it crosses the critical threshold."
    return " ".join([choice, change, meaning])


def explain_repetition(report: dict, positions: pd.DataFrame) -> str:
    events = sorted(report["repetitions"], key=lambda item: item["occurrences"], reverse=True)
    threefold = [item for item in events if item["occurrences"] >= 3]
    game_positions = positions[positions["game_number"] == report["game_number"]]
    if report["termination"] == "threefold repetition" and threefold:
        event = threefold[0]
        moves = ", ".join(event["moves"])
        text = (
            f"The final position has occurred {event['occurrences']} times, which is enough "
            f"for a threefold-repetition claim. The moves that produced it were {moves}."
        )
        if report["perpetual_check_repetition"]:
            text += (
                " Those visits were checking moves. Players often call that a perpetual check, "
                "but the laws of chess do not have a separate perpetual-check draw. The claim, "
                "if it is made, is a threefold repetition."
            )
        else:
            text += " The repeated moves were not a string of checks. The pieces were still on the board, and the players chose a move cycle that returned to the same position."
        forced_plies = []
        chosen_plies = []
        for ply in event["plies"]:
            if ply == 0:
                continue
            match = game_positions[game_positions["ply"] == ply]
            if match.empty:
                continue
            row = match.iloc[0]
            if row["only_legal_move"]:
                forced_plies.append(f"{row['move_number']}{'.' if row['side_to_move']=='White' else '...'}{row['played_move']}")
            elif int(row["centipawn_loss"]) <= 15:
                chosen_plies.append(row["played_move"])
        if forced_plies:
            text += " Forced replies in the cycle: " + ", ".join(forced_plies) + "."
        if chosen_plies:
            text += (
                " On the other visits the player had alternatives, and the move that continued "
                "the cycle was within 15 centipawns of Stockfish's choice, so the repetition "
                "was available rather than the only way to survive."
            )
        return text
    if report["termination"] == "agreement":
        text = (
            "The PGN result is a draw, and the final position is not checkmate, stalemate, "
            "insufficient material, a fifty-move draw, or a threefold repetition. "
            "The draw was therefore agreed."
        )
        near = [item for item in events if item["occurrences"] == 2]
        if near:
            sample = near[0]
            text += (
                f" A position had already occurred twice (after {', '.join(sample['moves'])}), "
                "so another repeat would have allowed a threefold claim, but the players stopped before that third occurrence."
            )
        if report["opposite_colored_bishops"]:
            text += (
                " The board has opposite-coloured bishops and no queens, rooks, or knights. "
                "That material is a well-known drawing tendency when neither side has a pawn that can be escorted to promotion. "
                "It is a chess reason to agree, not a proof that every defence was forced."
            )
        return text
    return f"The recorded termination is {report['termination']}."


def explain_chances(report: dict, summary: pd.Series) -> str:
    maximum = int(summary["max_eval_white_cp"])
    minimum = int(summary["min_eval_white_cp"])
    meaningful = int(summary["meaningful_advantage_positions"])
    text = (
        f"Across the game the White-perspective evaluation stays between {format_eval(minimum)} "
        f"and {format_eval(maximum)}. "
    )
    if meaningful == 0:
        text += (
            f"No position reaches the {200} centipawn band this project treats as a noticeable advantage. "
            "A plus score inside the equal or small-preference band is an engine leaning, not a winning chance."
        )
    else:
        text += (
            f"{meaningful} position{'s' if meaningful != 1 else ''} reach a noticeable advantage "
            "(at least two pawns, in the scale used here). "
            "That is the place to look for a missed chance, and only if the advantage survives more than one move "
            "and the side to move has a concrete way to improve."
        )
    final_band = advantage_band(int(summary["final_eval_white_cp"]))
    text += f" The final position is {final_band}, favouring {side_favored(int(summary['final_eval_white_cp']))}."
    return text


def explain_accuracy(summary: pd.Series) -> str:
    return (
        f"{summary['white_short']} (White) made {int(summary['moves_white'])} moves with a mean centipawn loss of "
        f"{summary['mean_cpl_white']} and a median of {summary['median_cpl_white']} "
        f"({int(summary['inaccuracies_white'])} inaccuracies, {int(summary['mistakes_white'])} mistakes, "
        f"{int(summary['blunders_white'])} blunders). "
        f"{summary['black_short']} (Black) made {int(summary['moves_black'])} moves with a mean of "
        f"{summary['mean_cpl_black']} and a median of {summary['median_cpl_black']} "
        f"({int(summary['inaccuracies_black'])} inaccuracies, {int(summary['mistakes_black'])} mistakes, "
        f"{int(summary['blunders_black'])} blunders). "
        "Inaccuracy means 50 to 99 centipawns, a mistake 100 to 299, and a blunder 300 or more. "
        "These cuts are defined for this notebook. They are not an official accuracy percentage."
    )


def explain_time(report: dict, positions: pd.DataFrame) -> str:
    subset = positions[positions["game_number"] == report["game_number"]]
    if not bool(subset["clock_seconds"].notna().any()):
        return "This PGN has no clock times, so the question of time pressure is left open."
    pressed = subset[subset["time_pressure"]]
    if pressed.empty:
        lowest = int(subset["clock_seconds"].min())
        return (
            "The Lichess broadcast clock matches this move list. "
            f"The lowest clock before the time control stays at {_clock_phrase(lowest)}, "
            "so neither player was under a minute before move 41. "
            "From move 41 the control adds 30 minutes and a 30-second increment."
        )
    bits = []
    for _, row in pressed.iterrows():
        bits.append(
            f"{_who(row)} had {_clock_phrase(int(row['clock_seconds']))} left for move {int(row['move_number'])} "
            f"({row['played_move']}, centipawn loss {int(row['centipawn_loss'])})"
        )
    return (
        "The Lichess broadcast clock matches this move list. Before move 41 there is no increment, "
        "so a clock under one minute is real time pressure. "
        + "; ".join(bits)
        + ". A short clock is not, by itself, evidence that the player misjudged the position."
    )


def game_narrative(report: dict, summary: pd.Series, positions: pd.DataFrame) -> str:
    opening = report["opening"]
    variation = report["variation"]
    label = opening if not variation else f"{opening}, {variation}"
    intro = (
        f"Game {report['game_number']} was played on {report['date']} in Geneva. "
        f"{report['white_short']} had White against {report['black_short']}. "
        f"The opening is {label} ({report['eco']}), and the game lasted {report['moves']} moves. "
        f"The result in the PGN is {report['result']}."
    )
    parts = [
        intro,
        explain_repetition(report, positions),
        explain_chances(report, summary),
        explain_accuracy(summary),
        explain_time(report, positions),
        f"At the end, {report['final_material']}",
    ]
    return " ".join(parts)
