"""Stockfish analysis with a position cache, so a second run does not start over."""

from __future__ import annotations

import json
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from src.config import (
    DATA_PROCESSED,
    ENGINE_DEPTH,
    ENGINE_HASH_MB,
    ENGINE_THREADS,
)
from src.data_collection import ensure_stockfish
from src.metrics import loss_for_mover, mate_to_cp
from src.pgn_validation import position_key

CACHE_PATH = DATA_PROCESSED / "engine_cache.json"


def engine_version(path: Path) -> str:
    with chess.engine.SimpleEngine.popen_uci(str(path)) as engine:
        return engine.id.get("name", "Stockfish")


def _cache_key(fen: str) -> str:
    return fen


def load_cache(version: str) -> dict:
    if not CACHE_PATH.exists():
        return {"meta": {}, "positions": {}}
    payload = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    meta = payload.get("meta", {})
    if (
        meta.get("version") != version
        or meta.get("depth") != ENGINE_DEPTH
        or meta.get("threads") != ENGINE_THREADS
        or meta.get("hash_mb") != ENGINE_HASH_MB
    ):
        return {"meta": {}, "positions": {}}
    return payload


def save_cache(cache: dict) -> None:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")


def _wdl_white(info: dict, board: chess.Board) -> tuple[int, int, int] | None:
    wdl = info.get("wdl")
    if wdl is None:
        return None
    # python-chess exposes engine WDL from the side to move.
    relative = getattr(wdl, "relative", wdl)
    try:
        wins, draws, losses = int(relative.wins), int(relative.draws), int(relative.losses)
    except AttributeError:
        wins, draws, losses = (int(part) for part in relative)
    if board.turn == chess.WHITE:
        return wins, draws, losses
    return losses, draws, wins


def _score_white(info: dict) -> tuple[int, int | None]:
    white_score = info["score"].white()
    if white_score.is_mate():
        mate = int(white_score.mate())
        return mate_to_cp(mate), mate
    return int(white_score.score(mate_score=10000)), None


def open_engine(path: Path) -> tuple[chess.engine.SimpleEngine, bool]:
    engine = chess.engine.SimpleEngine.popen_uci(str(path))
    wdl_supported = True
    try:
        engine.configure({"Threads": ENGINE_THREADS, "Hash": ENGINE_HASH_MB, "UCI_ShowWDL": True})
    except chess.engine.EngineError:
        wdl_supported = False
        engine.configure({"Threads": ENGINE_THREADS, "Hash": ENGINE_HASH_MB})
    return engine, wdl_supported


def analyse_board(engine: chess.engine.SimpleEngine, board: chess.Board, cache: dict) -> dict:
    fen = board.fen()
    cached = cache["positions"].get(_cache_key(fen))
    if cached is not None:
        return cached
    info = engine.analyse(board, chess.engine.Limit(depth=ENGINE_DEPTH))
    cp, mate = _score_white(info)
    pv = info.get("pv") or []
    best = pv[0].uci() if pv else ""
    wdl = _wdl_white(info, board)
    record = {
        "cp_white": cp,
        "mate": mate,
        "best_uci": best,
        "pv": " ".join(move.uci() for move in pv[:8]),
        "wdl_white": None if wdl is None else list(wdl),
        "depth": info.get("depth"),
    }
    cache["positions"][fen] = record
    return record


def analyse_games(games: list[chess.pgn.Game], clock_rows: list[dict]) -> tuple[list[dict], dict]:
    path = ensure_stockfish()
    version = engine_version(path)
    cache = load_cache(version)
    cache["meta"] = {
        "version": version,
        "depth": ENGINE_DEPTH,
        "threads": ENGINE_THREADS,
        "hash_mb": ENGINE_HASH_MB,
        "perspective": "white",
        "executable": str(path),
    }
    engine, wdl_supported = open_engine(path)
    cache["meta"]["wdl_supported"] = wdl_supported
    rows: list[dict] = []
    try:
        for index, game in enumerate(games, start=1):
            clocks = clock_rows[index - 1]["clocks"] if clock_rows[index - 1]["clocks_matched"] else []
            board = game.board()
            before = analyse_board(engine, board, cache)
            for ply, move in enumerate(game.mainline_moves(), start=1):
                fen_before = board.fen()
                san = board.san(move)
                white_moved = board.turn == chess.WHITE
                legal_moves = board.legal_moves.count()
                is_capture = board.is_capture(move)
                is_check = board.gives_check(move)
                only_legal = legal_moves == 1
                best_uci = before["best_uci"]
                best_san = ""
                if best_uci:
                    best_san = board.san(chess.Move.from_uci(best_uci))
                board.push(move)
                after = analyse_board(engine, board, cache)
                raw_loss = loss_for_mover(before["cp_white"], after["cp_white"], white_moved)
                # The move that the same search calls best has no centipawn loss.
                # A second search can still wobble by a few centipawns; that wobble
                # is stored separately and is not treated as a human error.
                played_is_best = bool(best_san) and san == best_san
                cpl = 0 if played_is_best else raw_loss
                swing = abs(after["cp_white"] - before["cp_white"])
                clock = clocks[ply - 1] if ply - 1 < len(clocks) else None
                fullmove = (ply + 1) // 2
                time_pressure = bool(
                    clock is not None and fullmove <= 40 and clock < 60
                )
                rows.append(
                    {
                        "game_number": index,
                        "ply": ply,
                        "move_number": fullmove,
                        "side_to_move": "White" if white_moved else "Black",
                        "mover": game.headers["White"] if white_moved else game.headers["Black"],
                        "fen": fen_before,
                        "fen_after": board.fen(),
                        "position_key_after": position_key(board),
                        "played_move": san,
                        "played_move_uci": move.uci(),
                        "engine_best_move": best_san,
                        "engine_best_move_uci": best_uci,
                        "evaluation_white_cp": after["cp_white"],
                        "evaluation_before_white_cp": before["cp_white"],
                        "mate_after": after["mate"],
                        "wdl_white_win": None if after["wdl_white"] is None else after["wdl_white"][0],
                        "wdl_white_draw": None if after["wdl_white"] is None else after["wdl_white"][1],
                        "wdl_white_loss": None if after["wdl_white"] is None else after["wdl_white"][2],
                        "centipawn_loss": cpl,
                        "search_delta_cp": raw_loss,
                        "eval_swing_cp": swing,
                        "is_engine_best": played_is_best,
                        "is_capture": is_capture,
                        "is_check": is_check,
                        "only_legal_move": only_legal,
                        "legal_moves": legal_moves,
                        "clock_seconds": clock,
                        "time_pressure": time_pressure,
                        "repetition_count_after": sum(
                            1
                            for earlier in range(ply)
                            if False
                        ),
                    }
                )
                before = after
                if ply % 20 == 0:
                    save_cache(cache)
                    print(f"Game {index}, ply {ply} analysed", flush=True)
            print(f"Game {index} complete ({rows[-1]['ply']} plies)", flush=True)
            save_cache(cache)
    finally:
        engine.quit()

    # Fill repetition counts from the position keys without another search.
    running: dict[tuple[int, str], int] = {}
    for row in rows:
        key = (row["game_number"], row["position_key_after"])
        running[key] = running.get(key, 0) + 1
        row["repetition_count_after"] = running[key]
    cache["meta"]["positions_cached"] = len(cache["positions"])
    save_cache(cache)
    settings_path = DATA_PROCESSED / "engine_settings.json"
    settings_path.write_text(json.dumps(cache["meta"], indent=2), encoding="utf-8")
    return rows, cache["meta"]
