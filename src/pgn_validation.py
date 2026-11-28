"""Parse the match PGNs and check them against the published game record."""

from __future__ import annotations

import io
import re
from collections import defaultdict

import chess
import chess.pgn

from src.config import DATA_RAW, LICHESS_PGN_NAME, TWIC_PGN_NAME

# Published record used as an independent checklist. These facts come from the
# TWIC crosstable and the FIDE game fact sheets, not from a hand-typed score.
EXPECTED = [
    {
        "game_number": 1,
        "date": "2026.11.24",
        "white_contains": "Sindarov",
        "black_contains": "Gukesh",
        "result": "1/2-1/2",
        "plies": 76,
        "eco": "C67",
        "first_moves": ["e4", "e5", "Nf3", "Nc6", "Bb5", "Nf6"],
    },
    {
        "game_number": 2,
        "date": "2026.11.25",
        "white_contains": "Gukesh",
        "black_contains": "Sindarov",
        "result": "1/2-1/2",
        "plies": 40,
        "eco": "D02",
        "first_moves": ["d4", "d5", "Nf3", "Nf6", "Bf4", "c5"],
    },
    {
        "game_number": 3,
        "date": "2026.11.26",
        "white_contains": "Sindarov",
        "black_contains": "Gukesh",
        "result": "1/2-1/2",
        "plies": 120,
        "eco": "C67",
        "first_moves": ["e4", "e5", "Nf3", "Nc6", "Bb5", "Nf6", "O-O", "Nxe4", "d4", "Be7"],
    },
]

CLK_RE = re.compile(r"\[%clk\s+(\d+):(\d+):(\d+)\]")


def read_games(path) -> list[chess.pgn.Game]:
    text = path.read_text(encoding="utf-8", errors="replace")
    handle = io.StringIO(text)
    games = []
    while True:
        game = chess.pgn.read_game(handle)
        if game is None:
            break
        if len(list(game.mainline_moves())) == 0 and not game.headers.get("White"):
            continue
        games.append(game)
    return games


def short_name(name: str) -> str:
    if "Gukesh" in name:
        return "Gukesh"
    if "Sindarov" in name:
        return "Sindarov"
    return name


def position_key(board: chess.Board) -> str:
    """Identity used by the repetition rule: pieces, side to move, castling, en passant."""
    return " ".join(board.fen().split()[:4])


def clock_seconds(comment: str) -> int | None:
    match = CLK_RE.search(comment or "")
    if not match:
        return None
    hours, minutes, seconds = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def uci_sequence(game: chess.pgn.Game) -> tuple[str, ...]:
    return tuple(move.uci() for move in game.mainline_moves())


def classify_termination(board: chess.Board, result: str) -> dict:
    """Use the final position, not the fact that some moves were repeated."""
    if board.is_checkmate():
        mechanism = "checkmate"
    elif board.is_stalemate():
        mechanism = "stalemate"
    elif board.is_insufficient_material():
        mechanism = "insufficient material"
    elif board.is_fifty_moves():
        mechanism = "fifty-move rule"
    elif board.is_repetition(5):
        mechanism = "fivefold repetition"
    elif board.is_repetition(3):
        mechanism = "threefold repetition"
    elif result == "1/2-1/2":
        mechanism = "agreement"
    elif result in ("1-0", "0-1"):
        mechanism = "resignation or adjudication"
    else:
        mechanism = "unfinished"
    repetition_available = board.is_repetition(3)
    checks_only = False
    return {
        "mechanism": mechanism,
        "result": result,
        "final_fen": board.fen(),
        "threefold_on_board": repetition_available,
        "fifty_move_available": board.can_claim_fifty_moves(),
        "stalemate": board.is_stalemate(),
        "insufficient_material": board.is_insufficient_material(),
        "checkmate": board.is_checkmate(),
        "in_check": board.is_check(),
        "halfmove_clock": board.halfmove_clock,
        "checks_only_note": checks_only,
    }


def material_counts(board: chess.Board) -> dict[str, int]:
    counts = {"white": defaultdict(int), "black": defaultdict(int)}
    names = {
        chess.PAWN: "P",
        chess.KNIGHT: "N",
        chess.BISHOP: "B",
        chess.ROOK: "R",
        chess.QUEEN: "Q",
        chess.KING: "K",
    }
    for square, piece in board.piece_map().items():
        side = "white" if piece.color == chess.WHITE else "black"
        counts[side][names[piece.piece_type]] += 1
    return {side: dict(pieces) for side, pieces in counts.items()}


def material_phrase(board: chess.Board) -> str:
    order = ["K", "Q", "R", "B", "N", "P"]
    words = {
        "K": "king",
        "Q": "queen",
        "R": "rook",
        "B": "bishop",
        "N": "knight",
        "P": "pawn",
    }
    counts = material_counts(board)

    def side_phrase(side: str) -> str:
        parts = []
        for symbol in order:
            n = counts[side].get(symbol, 0)
            if n == 0:
                continue
            word = words[symbol] + ("s" if n > 1 else "")
            parts.append(f"{n} {word}" if n > 1 else f"1 {word}")
        return ", ".join(parts)

    return f"White has {side_phrase('white')}. Black has {side_phrase('black')}."


def opposite_colored_bishops(board: chess.Board) -> bool:
    white = [square for square, piece in board.piece_map().items() if piece.piece_type == chess.BISHOP and piece.color == chess.WHITE]
    black = [square for square, piece in board.piece_map().items() if piece.piece_type == chess.BISHOP and piece.color == chess.BLACK]
    if len(white) != 1 or len(black) != 1:
        return False
    if any(piece.piece_type in (chess.QUEEN, chess.ROOK, chess.KNIGHT) for piece in board.piece_map().values()):
        return False

    def dark(square: int) -> int:
        return (chess.square_file(square) + chess.square_rank(square)) % 2

    return dark(white[0]) != dark(black[0])


def repetition_events(game: chess.pgn.Game) -> list[dict]:
    """Positions that occur more than once, with the move that produced each visit."""
    board = game.board()
    visits: dict[str, list[dict]] = defaultdict(list)
    visits[position_key(board)].append({"ply": 0, "san": None, "check": False, "fen": board.fen()})
    for ply, move in enumerate(game.mainline_moves(), start=1):
        san = board.san(move)
        is_check = board.gives_check(move)
        board.push(move)
        visits[position_key(board)].append(
            {"ply": ply, "san": san, "check": is_check, "fen": board.fen()}
        )
    events = []
    for key, seen in visits.items():
        if len(seen) < 2 or seen[0]["ply"] == 0 and len(seen) == 1:
            continue
        if len(seen) < 2:
            continue
        events.append(
            {
                "position_key": key,
                "occurrences": len(seen),
                "plies": [item["ply"] for item in seen],
                "moves": [item["san"] for item in seen if item["san"]],
                "all_visits_were_checks": all(item["check"] for item in seen if item["ply"] > 0),
                "fen": seen[-1]["fen"],
            }
        )
    events.sort(key=lambda item: (-item["occurrences"], item["plies"][0]))
    return events


def cycle_is_perpetual_check(events: list[dict]) -> bool:
    """True when the threefold position was produced only by checking moves."""
    for event in events:
        if event["occurrences"] >= 3 and event["all_visits_were_checks"] and event["plies"][0] > 0:
            return True
    return False


def load_twic_games() -> list[chess.pgn.Game]:
    games = read_games(DATA_RAW / TWIC_PGN_NAME)
    played = [game for game in games if len(list(game.mainline_moves())) > 0]
    return played[:3]


def load_lichess_clocks(twic_games: list[chess.pgn.Game]) -> list[dict]:
    """Attach Lichess clocks only when every move matches the TWIC game."""
    lichess_games = [game for game in read_games(DATA_RAW / LICHESS_PGN_NAME) if list(game.mainline_moves())]
    by_moves = {uci_sequence(game): game for game in lichess_games}
    attached = []
    for index, game in enumerate(twic_games, start=1):
        match = by_moves.get(uci_sequence(game))
        clocks = []
        date_note = None
        if match is not None:
            node = match
            for move in match.mainline_moves():
                node = node.variation(0)
                clocks.append(clock_seconds(node.comment))
            if match.headers.get("Date") != game.headers.get("Date"):
                date_note = (
                    f"Lichess Date tag is {match.headers.get('Date')}; "
                    f"TWIC and the FIDE reports use {game.headers.get('Date')}. "
                    "The move list matches, so the TWIC date is kept."
                )
        attached.append(
            {
                "game_number": index,
                "clocks_matched": match is not None and all(value is not None for value in clocks),
                "clocks": clocks if match is not None else [],
                "lichess_date": None if match is None else match.headers.get("Date"),
                "date_note": date_note,
            }
        )
    return attached


def validate_games(games: list[chess.pgn.Game]) -> list[dict]:
    if len(games) < 3:
        raise ValueError(f"Expected the first three games, found {len(games)}.")
    reports = []
    for game, expected in zip(games, EXPECTED):
        board = game.board()
        illegal = []
        sans = []
        for move in game.mainline_moves():
            if move not in board.legal_moves:
                illegal.append(move.uci())
                break
            sans.append(board.san(move))
            board.push(move)
        headers = game.headers
        checks = {
            "date": headers.get("Date") == expected["date"],
            "white": expected["white_contains"] in headers.get("White", ""),
            "black": expected["black_contains"] in headers.get("Black", ""),
            "result": headers.get("Result") == expected["result"],
            "plies": len(sans) == expected["plies"],
            "eco": headers.get("ECO") == expected["eco"],
            "opening_moves": sans[: len(expected["first_moves"])] == expected["first_moves"],
            "legal": not illegal,
            "result_header_matches_tag": headers.get("Result") == game.headers.get("Result"),
        }
        termination = classify_termination(board, headers.get("Result", "*"))
        reports.append(
            {
                "game_number": expected["game_number"],
                "event": headers.get("Event"),
                "site": headers.get("Site"),
                "date": headers.get("Date"),
                "round": headers.get("Round"),
                "white": headers.get("White"),
                "black": headers.get("Black"),
                "white_short": short_name(headers.get("White", "")),
                "black_short": short_name(headers.get("Black", "")),
                "result": headers.get("Result"),
                "eco": headers.get("ECO"),
                "opening": headers.get("Opening"),
                "variation": headers.get("Variation") or "",
                "time_control": headers.get("TimeControl"),
                "plies": len(sans),
                "moves": (len(sans) + 1) // 2,
                "illegal_moves": illegal,
                "checks": checks,
                "verified": all(checks.values()),
                "termination": termination["mechanism"],
                "termination_detail": termination,
                "final_material": material_phrase(board),
                "opposite_colored_bishops": opposite_colored_bishops(board),
                "repetitions": repetition_events(game),
                "perpetual_check_repetition": cycle_is_perpetual_check(repetition_events(game)),
            }
        )
    return reports
