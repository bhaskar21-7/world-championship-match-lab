"""Download public game files, piece images, and Stockfish if they are missing."""

from __future__ import annotations

import json
import shutil
import zipfile
from datetime import date
from pathlib import Path

import requests

from src.config import (
    ASSETS,
    DATA_RAW,
    DOWNLOAD_DATE,
    ENGINE_DIR,
    LICHESS_BROADCAST_PAGE,
    LICHESS_PGN_NAME,
    LICHESS_PGN_URL,
    PIECE_PNGS,
    STOCKFISH_EXE_NAME,
    STOCKFISH_RELEASE_URL,
    TWIC_PGN_NAME,
    TWIC_PGN_URL,
)

USER_AGENT = "world-championship-match-lab/1.0 (personal chess study)"


def _get(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120) as response:
        response.raise_for_status()
        with dest.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if chunk:
                    handle.write(chunk)


def ensure_pgns() -> dict[str, Path]:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    twic = DATA_RAW / TWIC_PGN_NAME
    lichess = DATA_RAW / LICHESS_PGN_NAME
    if not twic.exists() or twic.stat().st_size < 500:
        _get(TWIC_PGN_URL, twic)
    if not lichess.exists() or lichess.stat().st_size < 500:
        _get(LICHESS_PGN_URL, lichess)
    return {"twic": twic, "lichess": lichess}


def find_stockfish() -> Path | None:
    direct = ENGINE_DIR / STOCKFISH_EXE_NAME
    if direct.exists():
        return direct
    matches = sorted(ENGINE_DIR.rglob("stockfish*.exe"))
    return matches[0] if matches else None


def ensure_stockfish() -> Path:
    found = find_stockfish()
    if found is not None:
        return found
    ENGINE_DIR.mkdir(parents=True, exist_ok=True)
    archive = ENGINE_DIR / "stockfish-windows.zip"
    _get(STOCKFISH_RELEASE_URL, archive)
    extract_dir = ENGINE_DIR / "stockfish-extract"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    with zipfile.ZipFile(archive) as zipped:
        zipped.extractall(extract_dir)
    matches = sorted(extract_dir.rglob("*.exe"))
    if not matches:
        raise FileNotFoundError("The official Stockfish archive did not contain an executable.")
    target = ENGINE_DIR / STOCKFISH_EXE_NAME
    shutil.copyfile(matches[0], target)
    return target


def ensure_piece_images() -> Path:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, url in PIECE_PNGS.items():
        dest = ASSETS / f"{name}.png"
        if dest.exists() and dest.stat().st_size > 500:
            continue
        _get(url, dest)
    return ASSETS


def write_source_manifest(verification: list[dict]) -> Path:
    manifest = {
        "download_date": DOWNLOAD_DATE,
        "written_on": date.today().isoformat(),
        "primary_move_source": {
            "name": "The Week in Chess, Mark Crowther",
            "url": TWIC_PGN_URL,
            "event_page": "https://theweekinchess.com/chessnews/events/world-chess-championship-2026",
            "filename": f"data/raw/{TWIC_PGN_NAME}",
            "why": "A direct PGN of the match. FIDE's news pages confirm the players, dates, results, and move counts, but they do not publish a downloadable PGN.",
        },
        "clock_source": {
            "name": "Lichess broadcast of the FIDE World Chess Championship 2026",
            "url": LICHESS_PGN_URL,
            "page": LICHESS_BROADCAST_PAGE,
            "filename": f"data/raw/{LICHESS_PGN_NAME}",
            "why": "The TWIC file has no clock comments. Lichess clock comments are used only when the move sequence matches the TWIC game exactly. Lichess evaluation comments are ignored.",
        },
        "context_pages": [
            "https://www.fide.com/salesforce-fide-world-championship-match-a-draw-in-the-opening-game/",
            "https://www.fide.com/salesforce-fide-world-championship-match-gukesh-and-sindarov-size-each-other-up/",
            "https://www.fide.com/salesforce-fide-world-championship-game-3-a-tense-fight-ends-in-a-draw/",
        ],
        "games": verification,
    }
    path = DATA_RAW / "source_manifest.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path
