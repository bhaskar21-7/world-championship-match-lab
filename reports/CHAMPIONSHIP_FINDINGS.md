# Championship Findings Report — 2026 FIDE World Chess Championship (Games 1–3)

**Match:** GM Javokhir Sindarov (UZB, 2782) vs. GM D. Gukesh (IND, 2710)  
**Venue:** Geneva, Switzerland  
**Score after 3 Games:** 1.5 – 1.5 (all three games drawn)

---

## 1. Match Overview

| Game | Date | White | Black | Opening (ECO) | Moves | Result | Termination | Mean CPL (W / B) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026.11.24 | Sindarov | Gukesh | Ruy Lopez, Berlin Open (`C67`) | 38 | ½–½ | Threefold repetition (perpetual check) | 3.53 / 2.58 |
| 2 | 2026.11.25 | Gukesh | Sindarov | Queen's Bishop / London (`D02`) | 20 | ½–½ | Threefold repetition | 5.30 / 3.30 |
| 3 | 2026.11.26 | Sindarov | Gukesh | Ruy Lopez, Berlin Cordel (`C67`) | 60 | ½–½ | Mutual agreement | 2.57 / 2.27 |

---

## 2. Key Answers to Research Questions

1. **How accurately did the players play?**  
   Exceptionally accurately. Across 236 plies, mean centipawn loss was **2.94 cp** (median `0.0 cp`), with **0 blunders**, **0 mistakes**, and only **1 inaccuracy** (`14. a3` in Game 3, `55 cp`).
2. **How did winning chances change throughout the games?**  
   Never once did either player reach Stockfish's `noticeable advantage` band (`≥ 200 cp`). The maximum White-perspective evaluation across all 236 positions was **+66 cp** (Game 3) and the minimum was **-23 cp** (Game 1). Stockfish's draw WDL averaged **976.8‰** in Game 1, **963.4‰** in Game 2, and **972.6‰** in Game 3.
3. **Why did all three games end in draws?**  
   - **Game 1** ended by **threefold repetition** via a checking cycle (`33. Rg5+ Kh7 34. Rh5 Kg8 ... 38. Rh5 Kg8`) after balanced Berlin Endgame play.
   - **Game 2** ended by **threefold repetition** on move 20 (`17. Be5 Nd7 18. Bg3 Nf6 ...`) with full material on the board, where neither side had a realistic plan to unbalance the symmetrical London structure.
   - **Game 3** ended by **mutual agreement** on move 60 in an opposite-colored bishop endgame (`1 king, 1 bishop, 2 pawns` vs. `1 king, 1 bishop, 3 pawns`, `eval = 0 cp`).
4. **Did time pressure cause errors?**  
   Only **one** move in the entire three-game dataset was played under 60 seconds before the move-40 time control: Sindarov played `39. Bb4` in Game 3 with **8 seconds** remaining (`0` centipawn loss, matching Stockfish's top choice).
5. **How do the players compare?**  
   Both players performed at virtually identical precision (`2.88 cp` mean CPL for Gukesh vs. `3.00 cp` for Sindarov; Mann-Whitney $U = 7219.5, p = 0.5378$).

---

## 3. Visual Summary

All generated charts and board diagrams are stored in `reports/figures/`:
- `eval_trajectories.png` — Evaluation curves for Games 1–3
- `wdl_trajectories.png` — Stockfish WDL probability stacks
- `cpl_distribution.png` — Centipawn loss histograms and phase boxplots
- `clock_usage.png` — Clock remaining across moves
- `final_game_1.svg`, `final_game_2.svg`, `final_game_3.svg` — Final board positions
