# Technical Methodology — World Championship Match Lab

## 1. Data Sources & Verification

1. **Primary PGN Source (`data/raw/wch26_twic.pgn`)**: The Week in Chess (Mark Crowther), covering Games 1–3 of the 2026 FIDE World Chess Championship match (Javokhir Sindarov vs D. Gukesh, Geneva, Switzerland).
2. **Clock Source (`data/raw/wch26_lichess_broadcast.pgn`)**: Lichess broadcast PGN. Clock comments (`[%clk H:MM:SS]`) are attached **only** when the full UCI move sequence of a game matches the TWIC record move-for-move. Lichess broadcast dates (`2026.11.11`) differ from the actual playing dates (`2026.11.24`–`2026.11.26`), so TWIC/FIDE dates are preserved and logged in `data/raw/source_manifest.json`. Lichess embedded `[%eval ...]` comments are ignored to ensure single-engine reproducibility.
3. **Validation (`src/pgn_validation.py`)**: Every game is checked for legal moves, expected opening moves, ECO code, ply count, player names, and result consistency.

---

## 2. Stockfish Configuration & Position Caching

- **Engine**: Stockfish 19 (`engine/stockfish.exe`)
- **Depth**: Fixed `depth = 16` (`ENGINE_DEPTH = 16`)
- **Threads**: `1` (`ENGINE_THREADS = 1`) for deterministic, reproducible single-threaded search
- **Hash**: `128 MB` (`ENGINE_HASH_MB = 128`)
- **WDL Output**: `UCI_ShowWDL = True` (supported and enabled)
- **Caching (`data/processed/engine_cache.json`)**: Every unique FEN is cached with metadata (`version`, `depth`, `threads`, `hash_mb`). If any setting changes, the cache invalidates automatically.

---

## 3. Evaluation Perspective & Mate Handling

All centipawn evaluations are normalized to **White's perspective** (`+` favours White, `-` favours Black):
- **Mate conversion (`mate_to_cp`)**: Mate in $k$ is mapped to $\text{sign}(k) \cdot (10000 - \min(|k|, 9999))$ so closer mates have strictly larger magnitudes and dwarf ordinary centipawn scores.
- **WDL conversion (`_wdl_white`)**: Stockfish reports Win/Draw/Loss in permille (`0–1000`) from the side to move's perspective. If Black is to move, `(wins, draws, losses)` is swapped to `(losses, draws, wins)` so all WDL values are consistently White-perspective.

---

## 4. Centipawn Loss, Move Classification & Accuracy

- **Centipawn Loss (`loss_for_mover`)**:
  - Let $E_{\text{before}}$ be the White-perspective evaluation of the position *before* the move (representing the engine's best line), and $E_{\text{after}}$ be the evaluation *after* the played move.
  - For White: $\text{raw loss} = E_{\text{before}} - E_{\text{after}}$; for Black: $\text{raw loss} = E_{\text{after}} - E_{\text{before}}$.
  - If the played move equals Stockfish's top choice (`played_is_best == True`), `centipawn_loss = 0`. Otherwise, `centipawn_loss = max(0, raw_loss)` so minor search-depth wobble does not penalize a move that improved upon the prior search.
- **Move Classification Thresholds (`src/config.py`)**:
  - `accurate`: CPL `< 50`
  - `inaccuracy`: `50 ≤ CPL < 100`
  - `mistake`: `100 ≤ CPL < 300`
  - `blunder`: `CPL ≥ 300`
- **Critical Moments**: Flagged when `CPL ≥ 50` or `|E_after - E_before| ≥ 80 cp`. In quiet games where no move crosses these thresholds, the largest evaluation swing(s) are surfaced separately as `notable` rather than `critical`.
- **Transparent Accuracy Metric (`src/statistical_tests.py:cpl_to_accuracy`)**:
  $$\text{Accuracy}(\text{CPL}) = \text{clamp}_{[0,100]}\!\left(103.1668 \cdot e^{-0.04354 \cdot \text{CPL}} - 3.1669\right)$$
  **Limitations**: This is a descriptive exponential mapping of centipawn loss, not an official FIDE or Chess.com CAPS score. Centipawn loss is not strictly comparable across wildly different position types (e.g., sharp tactical melees vs. symmetrical endgames) and does not directly equal win-probability loss.

---

## 5. Statistical & Draw Analysis Methodology

- **Confidence Intervals**: Non-parametric percentile bootstrap (`2,000` resamples, `seed = 42`, `95%` CI) because centipawn loss is heavily right-skewed (`median = 0.0`).
- **Group Comparisons**: Two-sided Mann-Whitney U test (`scipy.stats.mannwhitneyu`), acknowledging that moves within a game are not strictly independent.
- **Correlations**: Spearman rank correlation (`scipy.stats.spearmanr`) for monotonic relationships between move number, clock remaining, legal move count, absolute evaluation, and draw WDL.
- **Draw Classification (`src/pgn_validation.py:classify_termination`)**: Strictly separates verified board/PGN rules (`threefold repetition`, `fivefold repetition`, `fifty-move rule`, `insufficient material`, `stalemate`) from `agreement` and from strategic explanations (`perpetual_check_repetition`, `opposite_colored_bishops`).
