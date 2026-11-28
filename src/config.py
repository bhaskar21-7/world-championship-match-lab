"""Paths, engine settings, and the move-quality thresholds used in this project."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
LINKEDIN = ROOT / "reports" / "linkedin"
ASSETS = ROOT / "assets" / "pieces"
ENGINE_DIR = ROOT / "engine"
NOTEBOOKS = ROOT / "notebooks"
REPORTS = ROOT / "reports"

TWIC_PGN_URL = "https://theweekinchess.com/assets/files/pgn/wch26.pgn"
TWIC_PGN_NAME = "wch26_twic.pgn"
LICHESS_PGN_URL = "https://lichess.org/api/broadcast/qfkdt8mn.pgn"
LICHESS_PGN_NAME = "wch26_lichess_broadcast.pgn"
LICHESS_BROADCAST_PAGE = "https://lichess.org/broadcast/fide-world-chess-championship-2026/qfkdt8mn"

STOCKFISH_RELEASE_URL = (
    "https://github.com/official-stockfish/Stockfish/releases/download/"
    "sf_19/stockfish-windows-x86-64-universal.zip"
)
STOCKFISH_EXE_NAME = "stockfish.exe"

# One consistent setting for every position. Depth 16 is the practical choice
# for a laptop: strong enough to separate equal positions from real advantages,
# without a multi-hour search.
ENGINE_DEPTH = 16
ENGINE_THREADS = 1
ENGINE_HASH_MB = 128

# Centipawn-loss bands used only in this project. They are fixed cutoffs, not
# a proprietary accuracy percentage.
CPL_INACCURACY = 50
CPL_MISTAKE = 100
CPL_BLUNDER = 300

# A critical moment needs a real swing, not a one-centipawn wobble.
CRITICAL_CPL = 50
CRITICAL_SWING = 80

# White-perspective evaluation bands. Positive means White is better.
EQUAL_CP = 40
SMALL_EDGE_CP = 100
NOTICEABLE_CP = 200
SUBSTANTIAL_CP = 350

# Time control: 120 minutes for 40 moves, then 30 minutes and a 30-second
# increment from move 41. A clock under a minute before move 41 is genuine
# time pressure because there is no increment yet.
TIME_PRESSURE_SECONDS = 60

DOWNLOAD_DATE = "2026-11-27"

PIECE_PNGS = {
    "wK": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/42/Chess_klt45.svg/240px-Chess_klt45.svg.png",
    "wQ": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Chess_qlt45.svg/240px-Chess_qlt45.svg.png",
    "wR": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/72/Chess_rlt45.svg/240px-Chess_rlt45.svg.png",
    "wB": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/Chess_blt45.svg/240px-Chess_blt45.svg.png",
    "wN": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/70/Chess_nlt45.svg/240px-Chess_nlt45.svg.png",
    "wP": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/45/Chess_plt45.svg/240px-Chess_plt45.svg.png",
    "bK": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f0/Chess_kdt45.svg/240px-Chess_kdt45.svg.png",
    "bQ": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/Chess_qdt45.svg/240px-Chess_qdt45.svg.png",
    "bR": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/ff/Chess_rdt45.svg/240px-Chess_rdt45.svg.png",
    "bB": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/98/Chess_bdt45.svg/240px-Chess_bdt45.svg.png",
    "bN": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ef/Chess_ndt45.svg/240px-Chess_ndt45.svg.png",
    "bP": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c7/Chess_pdt45.svg/240px-Chess_pdt45.svg.png",
}
