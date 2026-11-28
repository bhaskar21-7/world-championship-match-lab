# World Championship Match Lab (2026)

A reproducible statistical and Stockfish-based chess analysis laboratory for the **2026 FIDE World Chess Championship** match (GM Javokhir Sindarov vs. GM D. Gukesh, Geneva, Switzerland).

---

## Project Structure

```text
world-championship-match-lab/
├── app.py                         # Interactive Streamlit dashboard
├── run_pipeline.py                # End-to-end validation, Stockfish analysis, stats & figures
├── requirements.txt               # Python dependencies
├── data/
│   ├── raw/                       # Original PGNs (TWIC, Lichess broadcast) & source_manifest.json
│   └── processed/                 # CSV/Parquet/JSON datasets & engine_cache.json
├── engine/
│   ├── stockfish.exe              # Stockfish 19 (Windows x86-64)
│   └── STOCKFISH_COPYING.txt      # GPL license
├── notebooks/
│   ├── 01_championship_exploration_and_draws.ipynb
│   └── 02_engine_and_statistical_analysis.ipynb
├── reports/
│   ├── PROJECT_AUDIT.md
│   ├── TECHNICAL_METHODOLOGY.md
│   ├── STATISTICAL_ANALYSIS_REPORT.md
│   ├── CHAMPIONSHIP_FINDINGS.md
│   ├── CRITICAL_MOMENTS_AND_DRAWS.md
│   └── figures/                   # Matplotlib charts & SVG board diagrams
├── src/
│   ├── config.py                  # Paths, thresholds, Stockfish settings
│   ├── data_collection.py         # PGN/Stockfish/asset downloaders & manifest
│   ├── pgn_validation.py          # PGN parsing, validation, termination & repetition checks
│   ├── engine_analysis.py         # Cached Stockfish 19 analysis & WDL extraction
│   ├── metrics.py                 # White-perspective eval, CPL, error & advantage bands
│   ├── explanations.py            # Human-readable chess narratives
│   ├── statistics.py              # Position, game summary, critical & player tables
│   ├── statistical_tests.py       # Accuracy formula, bootstrap CIs, Mann-Whitney U, Spearman
│   └── visualizations.py          # Charts and SVG board generators
└── tests/                         # Pytest suite (72 tests)
```

---

## Setup & Installation

The project already includes a configured virtual environment in `.venv/`. To set up from scratch:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Running the Project

### 1. Run the Full Analysis Pipeline
Validates PGNs, attaches matching Lichess clock timestamps, runs Stockfish 19 (cached in `data/processed/engine_cache.json`), computes statistical summaries, and generates all figures:

```powershell
.\.venv\Scripts\python.exe run_pipeline.py
```

### 2. Launch the Interactive Dashboard
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

### 3. Run the Test Suite
```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

### 4. View or Re-run Notebooks
Open `notebooks/01_championship_exploration_and_draws.ipynb` or `notebooks/02_engine_and_statistical_analysis.ipynb` in JupyterLab or VS Code.

---

## Data Sources & Stockfish Configuration

- **Primary PGN**: `data/raw/wch26_twic.pgn` (The Week in Chess, Mark Crowther) — Games 1–3.
- **Clock Data**: `data/raw/wch26_lichess_broadcast.pgn` (Lichess broadcast), attached only when the UCI move list matches TWIC move-for-move.
- **Engine**: Stockfish 19 (`engine/stockfish.exe`), `depth = 16`, `Threads = 1`, `Hash = 128 MB`, `UCI_ShowWDL = True`.

---

## Methodology & Known Limitations

- **All evaluations are White-perspective** (`+` favours White, `-` favours Black).
- **Centipawn-loss thresholds**: `inaccuracy ≥ 50 cp`, `mistake ≥ 100 cp`, `blunder ≥ 300 cp`.
- **Transparent accuracy formula**: `clamp(103.1668 * exp(-0.04354 * CPL) - 3.1669, 0, 100)` — a project-specific descriptive mapping, not an official FIDE or Chess.com CAPS score.
- **Sample size**: Analysis covers the first 3 drawn games (`236` plies total, `118` per player). Moves within the same game are not strictly independent, so statistical tests should be interpreted as descriptive of these three games rather than predictive of the entire match.
