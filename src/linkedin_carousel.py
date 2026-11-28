"""Generate a clean, visual 6-slide LinkedIn carousel PDF (1080x1350) with real chessboards."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
import sys

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl_config"))

import chess
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import DATA_PROCESSED, LINKEDIN

W, H = 1080, 1350

DARK_BG = colors.HexColor("#111827")
LIGHT_BG = colors.HexColor("#F9FAFB")
CARD_BG = colors.HexColor("#FFFFFF")
CARD_DARK = colors.HexColor("#1F2937")
BLUE = colors.HexColor("#2563EB")
SKY = colors.HexColor("#38BDF8")
AMBER = colors.HexColor("#F59E0B")
INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#4B5563")
LIGHT_INK = colors.HexColor("#F9FAFB")
LIGHT_MUTED = colors.HexColor("#9CA3AF")
LINE = colors.HexColor("#E5E7EB")

FONT_PATH = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"

PIECE_GLYPHS = {
    (chess.KING, chess.WHITE): "♔",
    (chess.QUEEN, chess.WHITE): "♕",
    (chess.ROOK, chess.WHITE): "♖",
    (chess.BISHOP, chess.WHITE): "♗",
    (chess.KNIGHT, chess.WHITE): "♘",
    (chess.PAWN, chess.WHITE): "♙",
    (chess.KING, chess.BLACK): "♚",
    (chess.QUEEN, chess.BLACK): "♛",
    (chess.ROOK, chess.BLACK): "♜",
    (chess.BISHOP, chess.BLACK): "♝",
    (chess.KNIGHT, chess.BLACK): "♞",
    (chess.PAWN, chess.BLACK): "♟",
}


def render_board_png(
    fen: str,
    out_path: Path,
    size: int = 640,
    highlight_squares: dict[int, tuple[int, int, int]] | None = None,
    arrows: list[tuple[int, int, tuple[int, int, int]]] | None = None,
) -> Path:
    """Render a crisp, high-resolution chessboard PNG using Pillow + DejaVuSans."""
    board = chess.Board(fen)
    sq = size // 8
    img = Image.new("RGB", (sq * 8, sq * 8), "#F0D9B5")
    draw = ImageDraw.Draw(img)

    light = (240, 217, 181)
    dark = (181, 136, 99)

    for rank in range(8):
        for file in range(8):
            x0 = file * sq
            y0 = (7 - rank) * sq
            is_dark = (file + rank) % 2 == 0
            fill = dark if is_dark else light
            square = chess.square(file, rank)
            if highlight_squares and square in highlight_squares:
                fill = highlight_squares[square]
            draw.rectangle([x0, y0, x0 + sq, y0 + sq], fill=fill)

    coord_font = ImageFont.truetype(str(FONT_PATH), max(12, sq // 5))
    for i in range(8):
        is_dark = i % 2 == 0
        c_col = light if is_dark else dark
        draw.text((i * sq + sq - 14, 7 * sq + sq - 18), "abcdefgh"[i], font=coord_font, fill=c_col)
        r_col = light if is_dark else dark
        draw.text((4, (7 - i) * sq + 3), str(i + 1), font=coord_font, fill=r_col)

    piece_font = ImageFont.truetype(str(FONT_PATH), int(sq * 0.78))
    for square, piece in board.piece_map().items():
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        cx = file * sq + sq / 2
        cy = (7 - rank) * sq + sq / 2
        glyph = PIECE_GLYPHS[(piece.piece_type, piece.color)]
        if piece.color == chess.WHITE:
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                draw.text((cx + dx, cy + dy), glyph, font=piece_font, fill=(30, 30, 30), anchor="mm")
            draw.text((cx, cy), glyph, font=piece_font, fill=(255, 255, 255), anchor="mm")
        else:
            draw.text((cx, cy), glyph, font=piece_font, fill=(20, 20, 20), anchor="mm")

    if arrows:
        for from_sq, to_sq, col in arrows:
            fx = chess.square_file(from_sq) * sq + sq / 2
            fy = (7 - chess.square_rank(from_sq)) * sq + sq / 2
            tx = chess.square_file(to_sq) * sq + sq / 2
            ty = (7 - chess.square_rank(to_sq)) * sq + sq / 2
            draw.line([(fx, fy), (tx, ty)], fill=col, width=max(5, sq // 10))
            draw.ellipse([tx - 8, ty - 8, tx + 8, ty + 8], fill=col)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def render_clean_clock_chart(positions: pd.DataFrame, out_path: Path) -> Path:
    """Render a clean, single-game clock chart for Game 3 (the 8-second moment)."""
    g3 = positions[positions["game_number"] == 3].sort_values("ply")
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    for side, col, label in [
        ("White", "#2563EB", "Sindarov (White)"),
        ("Black", "#DC2626", "Gukesh (Black)"),
    ]:
        sub = g3[g3["side_to_move"] == side]
        ax.plot(sub["move_number"], sub["clock_seconds"] / 60.0, color=col, linewidth=2.5, label=label)

    ax.axhline(1.0, color="#F59E0B", linestyle="--", linewidth=1.5, label="1-min warning")
    ax.scatter([39], [8 / 60.0], color="#F59E0B", s=90, zorder=5)
    ax.annotate(
        "Move 39: 8 sec left!",
        xy=(39, 8 / 60.0),
        xytext=(26, 24),
        arrowprops=dict(arrowstyle="->", color="#111827", lw=1.5),
        fontsize=11,
        fontweight="bold",
        color="#111827",
    )

    ax.set_title("Game 3 Clock Remaining (Minutes)", fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel("Move Number", fontsize=11)
    ax.set_ylabel("Minutes Left", fontsize=11)
    ax.set_ylim(0, 130)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _footer(c: canvas.Canvas, num: int, total: int, dark: bool = False) -> None:
    c.setFont("Helvetica", 20)
    c.setFillColor(LIGHT_MUTED if dark else MUTED)
    c.drawString(72, 50, "2026 World Chess Championship • Sindarov vs. Gukesh")
    c.drawRightString(W - 72, 50, f"{num} / {total}")


def _wrap(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_w: float,
    font: str = "Helvetica",
    size: int = 28,
    leading: int = 38,
    color=INK,
) -> float:
    c.setFont(font, size)
    c.setFillColor(color)
    words = text.split()
    line = ""
    cy = y
    for w in words:
        cand = f"{line} {w}".strip()
        if c.stringWidth(cand, font, size) <= max_w:
            line = cand
        else:
            c.drawString(x, cy, line)
            cy -= leading
            line = w
    if line:
        c.drawString(x, cy, line)
        cy -= leading
    return cy


def _card(c: canvas.Canvas, x: float, y: float, w: float, h: float, big: str, title: str, sub: str = "", dark: bool = False) -> None:
    c.setFillColor(CARD_DARK if dark else CARD_BG)
    c.setStrokeColor(SKY if dark else LINE)
    c.setLineWidth(2)
    c.roundRect(x, y, w, h, 18, fill=1, stroke=1)

    c.setFont("Helvetica-Bold", 50)
    c.setFillColor(SKY if dark else BLUE)
    c.drawString(x + 28, y + h - 74, big)

    c.setFont("Helvetica-Bold", 24)
    c.setFillColor(LIGHT_INK if dark else INK)
    c.drawString(x + 28, y + h - 116, title)

    if sub:
        c.setFont("Helvetica", 20)
        c.setFillColor(LIGHT_MUTED if dark else MUTED)
        c.drawString(x + 28, y + 26, sub)


def build_carousel() -> Path:
    LINKEDIN.mkdir(parents=True, exist_ok=True)
    tmp_dir = LINKEDIN / "_assets"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    positions = pd.read_csv(DATA_PROCESSED / "positions.csv")
    critical = pd.read_csv(DATA_PROCESSED / "critical_moments.csv")
    validation = json.loads((DATA_PROCESSED / "validation.json").read_text(encoding="utf-8"))
    stats = json.loads((DATA_PROCESSED / "statistical_findings.json").read_text(encoding="utf-8"))
    overall = stats["overall_cpl"]

    g3_crit = critical[critical["game_number"] == 3].iloc[0]
    crit_board_png = render_board_png(
        g3_crit["fen"],
        tmp_dir / "g3_crit.png",
        size=640,
        arrows=[
            (chess.parse_square("a2"), chess.parse_square("a3"), (220, 38, 38)),
            (chess.parse_square("c2"), chess.parse_square("c3"), (22, 163, 74)),
        ],
    )
    final_pngs = []
    for rep in validation:
        g = rep["game_number"]
        final_pngs.append(
            render_board_png(rep["termination_detail"]["final_fen"], tmp_dir / f"final_{g}.png", size=440)
        )
    clock_png = render_clean_clock_chart(positions, tmp_dir / "g3_clock.png")

    out_pdf = LINKEDIN / "wch2026_linkedin_carousel.pdf"
    c = canvas.Canvas(str(out_pdf), pagesize=(W, H))
    total = 6

    # SLIDE 1: Clean Hook
    c.setFillColor(DARK_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(AMBER)
    c.drawString(72, H - 110, "STOCKFISH 19 ANALYSIS • GAMES 1–3")

    _wrap(
        c,
        "Sindarov vs. Gukesh: Why 3 World Championship Games Ended in 3 Draws",
        72,
        H - 180,
        W - 144,
        font="Helvetica-Bold",
        size=54,
        leading=66,
        color=LIGHT_INK,
    )
    _wrap(
        c,
        "I ran every move from Geneva through Stockfish 19 in Python. Here is what actually happened on the board.",
        72,
        H - 430,
        W - 144,
        font="Helvetica",
        size=30,
        leading=42,
        color=LIGHT_MUTED,
    )

    _card(c, 72, 260, 290, 210, "1.5–1.5", "Match Score", "All 3 games drawn", dark=True)
    _card(c, 395, 260, 290, 210, "236", "Moves Analysed", "118 per player", dark=True)
    _card(c, 718, 260, 290, 210, "0", "Blunders", "Near-perfect play", dark=True)

    c.setFont("Helvetica-Bold", 26)
    c.setFillColor(SKY)
    c.drawString(72, 145, "Swipe to see the key positions  →")
    _footer(c, 1, total, dark=True)
    c.showPage()

    # SLIDE 2: How Accurate Were They?
    c.setFillColor(LIGHT_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(BLUE)
    c.drawString(72, H - 105, "01 / HOW ACCURATE WAS THE CHESS?")

    _wrap(
        c,
        "236 Half-Moves. Zero Blunders. Zero Mistakes.",
        72,
        H - 165,
        W - 144,
        font="Helvetica-Bold",
        size=50,
        leading=60,
        color=INK,
    )

    _card(c, 72, 760, 450, 210, f"{overall['zero_cpl_rate_pct']}%", "Zero-Loss Moves", "Matched engine evaluation")
    _card(c, 558, 760, 450, 210, f"{overall['mean_cpl']} cp", "Average Loss", "100 cp = 1 pawn")
    _card(c, 72, 510, 450, 210, "2.88 cp", "Gukesh Avg Loss", "0 inaccuracies")
    _card(c, 558, 510, 450, 210, "3.00 cp", "Sindarov Avg Loss", "1 inaccuracy")

    _wrap(
        c,
        "To put that in perspective: losing 3 centipawns per move means neither player gave the other even a single pawn's worth of advantage across three full classical games.",
        72,
        420,
        W - 144,
        font="Helvetica",
        size=28,
        leading=40,
        color=MUTED,
    )
    _footer(c, 2, total)
    c.showPage()

    # SLIDE 3: The Only Slip (With Real Chessboard!)
    c.setFillColor(DARK_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(AMBER)
    c.drawString(72, H - 100, "02 / THE BIGGEST MOMENT")

    _wrap(
        c,
        "Game 3, Move 14: The Only Inaccuracy",
        72,
        H - 155,
        W - 144,
        font="Helvetica-Bold",
        size=46,
        leading=56,
        color=LIGHT_INK,
    )

    board_size = 560
    c.drawImage(ImageReader(str(crit_board_png)), (W - board_size) / 2, 470, width=board_size, height=board_size)

    c.setFont("Helvetica-Bold", 24)
    c.setFillColor(LIGHT_INK)
    c.drawCentredString(W / 2, 425, "Red: 14. a3 (played)   •   Green: 14. c3 (Stockfish best)")

    _wrap(
        c,
        "After 14. a3, White's edge dropped from +0.65 to +0.10. Gukesh immediately traded queens with 14...Qb5 and 15...Qc4, neutralizing the opening pressure.",
        72,
        355,
        W - 144,
        font="Helvetica",
        size=27,
        leading=38,
        color=LIGHT_MUTED,
    )
    _footer(c, 3, total, dark=True)
    c.showPage()

    # SLIDE 4: Why All 3 Games Ended in Draws (With 3 Final Boards!)
    c.setFillColor(LIGHT_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(BLUE)
    c.drawString(72, H - 100, "03 / FINAL POSITIONS")

    _wrap(
        c,
        "Why Every Game Ended in a Draw",
        72,
        H - 155,
        W - 144,
        font="Helvetica-Bold",
        size=48,
        leading=58,
        color=INK,
    )

    draw_notes = [
        ("Game 1 (38 moves)", "Perpetual check repetition", "Both sides had 2 rooks, 2 minor pieces & 4 pawns."),
        ("Game 2 (20 moves)", "Early threefold repetition", "All 16 pieces still on the board — symmetrical structure."),
        ("Game 3 (60 moves)", "Opposite-colored bishops", "Black had an extra pawn, but White blockaded cleanly (0.00)."),
    ]
    y_positions = [860, 560, 260]
    for png_path, (title, tag, desc), y_top in zip(final_pngs, draw_notes, y_positions):
        c.setFillColor(CARD_BG)
        c.setStrokeColor(LINE)
        c.setLineWidth(2)
        c.roundRect(72, y_top, W - 144, 250, 16, fill=1, stroke=1)

        c.drawImage(ImageReader(str(png_path)), 92, y_top + 20, width=210, height=210)

        tx = 330
        c.setFont("Helvetica-Bold", 28)
        c.setFillColor(INK)
        c.drawString(tx, y_top + 195, title)

        c.setFont("Helvetica-Bold", 22)
        c.setFillColor(BLUE)
        c.drawString(tx, y_top + 155, tag)

        _wrap(c, desc, tx, y_top + 110, W - 72 - tx - 24, font="Helvetica", size=22, leading=30, color=MUTED)

    _footer(c, 4, total)
    c.showPage()

    # SLIDE 5: 8 Seconds on the Clock!
    c.setFillColor(LIGHT_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(BLUE)
    c.drawString(72, H - 100, "04 / ICE IN THE VEINS")

    _wrap(
        c,
        "8 Seconds Left. Still Played the #1 Engine Move.",
        72,
        H - 160,
        W - 144,
        font="Helvetica-Bold",
        size=48,
        leading=58,
        color=INK,
    )

    c.drawImage(ImageReader(str(clock_png)), 72, 580, width=W - 144, height=390)

    _wrap(
        c,
        "In Game 3, Sindarov reached Move 39 with only 8 seconds left before getting his 30-minute bonus at Move 40. Under extreme time pressure, he played 39. Bb4 — Stockfish's exact #1 choice (0 centipawn loss).",
        72,
        490,
        W - 144,
        font="Helvetica",
        size=28,
        leading=40,
        color=INK,
    )
    _footer(c, 5, total)
    c.showPage()

    # SLIDE 6: The Lab / Outro
    c.setFillColor(DARK_BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(SKY)
    c.drawString(72, H - 110, "05 / HOW I BUILT THIS")

    _wrap(
        c,
        "World Championship Match Lab",
        72,
        H - 180,
        W - 144,
        font="Helvetica-Bold",
        size=54,
        leading=64,
        color=LIGHT_INK,
    )
    _wrap(
        c,
        "I built an interactive Python + Streamlit dashboard to replay every move, sync Stockfish 19 evaluations with clock times, and explain why games end in draws.",
        72,
        H - 310,
        W - 144,
        font="Helvetica",
        size=28,
        leading=40,
        color=LIGHT_MUTED,
    )

    c.setFillColor(CARD_DARK)
    c.setStrokeColor(SKY)
    c.setLineWidth(2)
    c.roundRect(72, 300, W - 144, 420, 20, fill=1, stroke=1)

    features = [
        "1.  Interactive Chessboard synced with evaluation & WDL graphs",
        "2.  Automatic Critical Moment finder (with engine arrows)",
        "3.  Draw Detector (perpetual check vs. repetition vs. agreement)",
        "4.  Clock & Time-Pressure tracker from live broadcast PGNs",
        "5.  72 automated tests verifying every calculation",
    ]
    fy = 650
    for feat in features:
        c.setFont("Helvetica", 25)
        c.setFillColor(LIGHT_INK)
        c.drawString(104, fy, feat)
        fy -= 68

    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(AMBER)
    c.drawString(72, 170, "Who wins Game 4 — Sindarov or Gukesh? Drop your prediction!")
    _footer(c, 6, total, dark=True)
    c.showPage()

    c.save()
    return out_pdf


if __name__ == "__main__":
    out = build_carousel()
    print(f"Carousel PDF created: {out}")
