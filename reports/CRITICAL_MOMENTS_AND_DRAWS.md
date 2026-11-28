# Critical Moments & Draw Investigation Report

## 1. Critical & Notable Moments

Because all three games were tightly contested and stayed within `[-23 cp, +66 cp]`, only **one** move crossed the project's critical threshold (`CPL ≥ 50` or `swing ≥ 80 cp`). For Games 1 and 2, the largest evaluation shifts are reported as **notable** rather than critical.

### Game 1 — Move 21 (`21. g4`, Ply 41) — Notable
- **Player:** Javokhir Sindarov (White)
- **Played:** `21. g4` | **Stockfish Best:** `21. Ne1`
- **Evaluation:** `+50 cp` → `+6 cp` (`CPL = 44 cp`, `swing = 44 cp`)
- **Interpretation:** Both positions remain inside or on the border of the equal/small-preference band; `21. g4` relaxed White's slight pressure in the Berlin endgame and led to simplifications.
- **Diagram:** `reports/figures/critical_game_1_ply_41.svg`

### Game 2 — Move 7 (`7...Qb6`, Ply 14) — Notable
- **Player:** Javokhir Sindarov (Black)
- **Played:** `7...Qb6` | **Stockfish Best:** `7...Nd7`
- **Evaluation:** `+8 cp` → `+31 cp` (`CPL = 23 cp`, `swing = 23 cp`)
- **Interpretation:** A minor shift inside a completely level London System opening.
- **Diagram:** `reports/figures/critical_game_2_ply_14.svg`

### Game 3 — Move 14 (`14. a3`, Ply 27) — **CRITICAL (Inaccuracy)**
- **Player:** Javokhir Sindarov (White)
- **Played:** `14. a3` | **Stockfish Best:** `14. c3`
- **Evaluation:** `+65 cp` → `+10 cp` (`CPL = 55 cp`, `swing = 55 cp`)
- **Interpretation:** The sole inaccuracy across all 236 plies. `14. a3` allowed Black (`14...Qb5`) to equalize immediately and force queen trades (`15. Be3 Qc4 16. b3 Qxd4`), neutralizing White's small opening edge.
- **Diagram:** `reports/figures/critical_game_3_ply_27.svg`

---

## 2. Draw Investigation: Why Equal Games Ended in Draws

### Game 1: Threefold Repetition via Perpetual Check
- **Verified Termination:** `threefold repetition` (position after `34. Rh5 Kg8`, `36. Rh5 Kg8`, `38. Rh5 Kg8`).
- **Mechanism:** Every visit in the cycle involved checking moves (`33. Rg5+ Kh7`, `35. Rg5+ Kh7`, `37. Rg5+ Kh7`). While colloquially called perpetual check, under FIDE Laws of Chess the legal draw claim is **threefold repetition**.
- **Material Remaining:** Equal material — `1 king, 2 rooks, 1 bishop, 1 knight, 4 pawns` per side.

### Game 2: Threefold Repetition with Full Material
- **Verified Termination:** `threefold repetition` (position after `16...Nf6`, `18...Nf6`, `20...Nf6`, and `17. Be5`, `19. Be5`).
- **Mechanism:** Non-checking repetition (`perpetual_check_repetition = False`). All queens, rooks, bishops, and 8 pawns remained on the board.
- **Strategic Context:** In the symmetrical London structure, `17. Be5 Nd7 18. Bg3 Nf6` offered neither side a constructive pawn break without risking overextension; both moves were within 15 cp of Stockfish's top choice, so the repetition was mutually acceptable rather than forced.

### Game 3: Mutual Agreement in Opposite-Colored Bishop Endgame
- **Verified Termination:** `agreement` (60 moves, `120` plies; final position `8/8/b7/2p4p/P6P/2Kp1k2/3B4/8 w - - 11 61`).
- **Material Remaining:** White has `1 king, 1 bishop, 2 pawns`; Black has `1 king, 1 bishop, 3 pawns`.
- **Strategic Context:** `opposite_colored_bishops = True` (no queens, rooks, or knights). Despite Black being an extra pawn up, the white king and dark-squared bishop blockade Black's pawns on light/dark squares (`eval = 0 cp`, `draw WDL = 1000‰` at the end), leaving zero realistic winning chances.
