# Statistical Analysis Report — WCh 2026 (Games 1–3)

**Dataset:** `data/processed/positions.csv` (`236` plies across `3` games, `118` plies per player)  
**Engine:** Stockfish 19, depth `16`, single-threaded, `128 MB` hash (`228` unique positions cached)

---

## 1. Overall Centipawn Loss & Accuracy Distribution

| Metric | Value |
|---|---|
| Total Plies Analysed | 236 |
| Mean CPL | **2.94 cp** (95% bootstrap CI: `[2.04, 3.90]`) |
| Standard Deviation | 7.26 cp |
| Median CPL | **0.0 cp** (IQR: `2.0 cp`) |
| 90th / 95th Percentile CPL | 11.0 cp / 16.5 cp |
| Maximum CPL | 55 cp (Game 3, move `14. a3`) |
| Zero-CPL Rate | **71.6%** of all moves |
| Engine Best-Move Agreement | **63.6%** of all moves |
| Aggregate Accuracy (from Mean CPL) | **87.60** |

The centipawn loss distribution is heavily right-skewed: over 71% of moves incur zero centipawn loss, and 95% of all moves incur at most 16.5 cp loss.

---

## 2. Player Comparison (Sindarov vs. Gukesh)

| Metric | D. Gukesh | Javokhir Sindarov |
|---|---|---|
| Total Moves (Plies) | 118 (20 White, 98 Black) | 118 (98 White, 20 Black) |
| Mean CPL (95% Bootstrap CI) | **2.88 cp** `[1.82, 4.19]` | **3.00 cp** `[1.71, 4.47]` |
| Median CPL (IQR) | 0.0 cp (`2.0`) | 0.0 cp (`1.75`) |
| Max CPL | 38 cp | 55 cp |
| Engine Best-Move Rate | 61.0% | 66.1% |
| Accuracy (from Mean CPL) | 87.84 | 87.37 |
| Mean Move-Level Accuracy | 90.65 | 91.12 |
| Inaccuracies / Mistakes / Blunders | 0 / 0 / 0 | 1 / 0 / 0 |

### Hypothesis Test
- **Mann-Whitney U Test (two-sided):** $U = 7219.5$, $p = 0.5378$.
- **Interpretation:** There is **no statistically significant difference** in move-by-move centipawn loss between Gukesh and Sindarov across the first three games ($p = 0.5378 \gg 0.05$). Note that with only 3 games (and asymmetric color distribution: Sindarov had White twice, Gukesh once), sample size is small and individual moves within a game are not strictly independent.

---

## 3. Game Phase Breakdown

| Phase | Plies | Mean CPL (95% CI) | Median CPL | Engine Best % | Mean Eval Swing | Captures | Checks |
|---|---|---|---|---|---|---|---|
| Opening (moves ≤ 12, queens on) | 63 | 3.71 `[1.92, 5.86]` | 0.0 | 65.1% | 6.17 cp | 13 | 1 |
| Middlegame (moves > 12, queens on) | 24 | 5.62 `[1.92, 11.00]` | 0.0 | 54.2% | 7.83 cp | 1 | 0 |
| Endgame (no queens) | 149 | **2.18** `[1.31, 3.14]` | 0.0 | 64.4% | 3.89 cp | 25 | 14 |

Precision was highest in the **endgame** (`mean CPL = 2.18 cp` across 149 plies) and lowest in the brief **middlegame** segments (`mean CPL = 5.62 cp` across 24 plies, which includes Game 3's sole inaccuracy `14. a3`).

---

## 4. Spearman Rank Correlations

| Variable Pair | $n$ | Spearman $\rho$ | $p$-value | Interpretation |
|---|---|---|---|---|
| Move number vs. Draw WDL (permille) | 236 | **+0.9079** | < 0.0001 | Draw probability rises strongly as games progress |
| Legal moves available vs. CPL | 236 | **+0.1712** | 0.0084 | More legal options weakly correlate with higher CPL |
| Move number vs. CPL | 236 | **-0.1529** | 0.0187 | Slight decrease in CPL in later, simpler positions |
| Absolute eval vs. CPL | 236 | **+0.1444** | 0.0265 | Slightly higher CPL when eval is non-zero |
| Remaining clock (s) vs. CPL | 236 | **+0.1343** | 0.0392 | Higher CPL occurred earlier when clocks were fuller |

Note that the positive correlation between remaining clock and CPL reflects that the largest deviations occurred in the opening/early middlegame (e.g., `14. a3` with 4,695s on the clock), whereas Sindarov played accurately even during his single sub-minute time-pressure move in Game 3 (`39. Bb4`, 8s remaining, `0` CPL).

---

## 5. Outlier Detection

Using Tukey's IQR fence (`Q3 + 1.5 * IQR`) with a minimum floor of `20 cp`, `10` plies were flagged in `data/processed/cpl_outliers.csv`. Only **1** ply across the entire 236-ply dataset reached the inaccuracy threshold (`CPL ≥ 50`): Game 3, `14. a3` (`CPL = 55`). No mistakes (`≥ 100 cp`) or blunders (`≥ 300 cp`) occurred.
