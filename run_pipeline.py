"""Run the complete analysis pipeline: validate → analyse → summarise → save."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# Ensure the project root is on the path
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import DATA_PROCESSED, DATA_RAW, REPORTS
from src.data_collection import ensure_stockfish, write_source_manifest
from src.engine_analysis import analyse_games, engine_version
from src.pgn_validation import (
    load_lichess_clocks,
    load_twic_games,
    validate_games,
)
from src.statistics import (
    build_critical_table,
    build_game_summary,
    build_position_table,
    build_repetition_table,
    player_totals,
)
from src.statistical_tests import (
    compute_correlations,
    cpl_distribution_summary,
    detect_outliers,
    game_tactical_counts,
    phase_breakdown,
    player_comparison_stats,
)
from src.visualizations import generate_all_figures


def main() -> None:
    start = time.time()
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    # --- Step 1: Verify Stockfish -----------------------------------------
    sf_path = ensure_stockfish()
    version = engine_version(sf_path)
    print(f"Stockfish: {version} at {sf_path}")

    # --- Step 2: Load and validate PGNs -----------------------------------
    print("\n=== Loading PGN games ===")
    games = load_twic_games()
    print(f"Loaded {len(games)} games from TWIC PGN")

    validation = validate_games(games)
    for report in validation:
        status = "VERIFIED" if report["verified"] else "FAILED"
        print(f"  Game {report['game_number']}: {report['white_short']} vs {report['black_short']} "
              f"({report['result']}, {report['moves']} moves) -- {status}")
        if not report["verified"]:
            for check, passed in report["checks"].items():
                if not passed:
                    print(f"    FAILED: {check}")

    # Save validation results
    val_path = DATA_PROCESSED / "validation.json"
    val_path.write_text(json.dumps(validation, indent=2, default=str), encoding="utf-8")
    print(f"  Validation saved to {val_path}")

    # Write source manifest
    manifest_path = write_source_manifest(validation)
    print(f"  Source manifest saved to {manifest_path}")

    # --- Step 3: Load clock data -------------------------------------------
    print("\n=== Loading clock data ===")
    clocks = load_lichess_clocks(games)
    for clock in clocks:
        status = "matched" if clock["clocks_matched"] else "not matched"
        n_clocks = len(clock["clocks"]) if clock["clocks_matched"] else 0
        print(f"  Game {clock['game_number']}: clocks {status} ({n_clocks} timestamps)")
        if clock["date_note"]:
            print(f"    Note: {clock['date_note']}")
    clocks_path = DATA_PROCESSED / "clocks.json"
    clocks_path.write_text(json.dumps(clocks, indent=2), encoding="utf-8")

    # --- Step 4: Stockfish analysis ----------------------------------------
    print("\n=== Running Stockfish analysis (depth 16) ===")
    print("  This may take several minutes per game...")
    rows, meta = analyse_games(games, clocks)
    print(f"  Analysed {len(rows)} positions across {len(games)} games")
    print(f"  Engine: {meta.get('version')}, depth {meta.get('depth')}, "
          f"{meta.get('positions_cached', 0)} positions cached")

    # --- Step 5: Build DataFrames ------------------------------------------
    print("\n=== Building analysis tables ===")
    positions = build_position_table(rows)
    positions.to_csv(DATA_PROCESSED / "positions.csv", index=False)
    positions.to_parquet(DATA_PROCESSED / "positions.parquet", index=False)
    print(f"  Position table: {len(positions)} rows, saved to CSV and Parquet")

    game_summary = build_game_summary(positions, validation, clocks)
    game_summary.to_csv(DATA_PROCESSED / "game_summary.csv", index=False)
    print(f"  Game summary: {len(game_summary)} rows")

    critical = build_critical_table(positions)
    critical.to_csv(DATA_PROCESSED / "critical_moments.csv", index=False)
    print(f"  Critical moments: {len(critical)} rows")

    repetitions = build_repetition_table(validation)
    repetitions.to_csv(DATA_PROCESSED / "repetitions.csv", index=False)
    print(f"  Repetition table: {len(repetitions)} rows")

    totals = player_totals(positions)
    totals.to_csv(DATA_PROCESSED / "player_totals.csv", index=False)
    print(f"  Player totals: {len(totals)} rows")

    # --- Step 6: Statistical findings & figures ----------------------------
    print("\n=== Running statistical analysis & generating figures ===")
    phase_df = phase_breakdown(positions)
    phase_df.to_csv(DATA_PROCESSED / "phase_breakdown.csv", index=False)

    tactical_df = game_tactical_counts(positions)
    tactical_df.to_csv(DATA_PROCESSED / "game_tactical_counts.csv", index=False)

    outliers_df = detect_outliers(positions)
    outliers_df.to_csv(DATA_PROCESSED / "cpl_outliers.csv", index=False)

    stats_payload = {
        "overall_cpl": cpl_distribution_summary(positions),
        "player_comparison": player_comparison_stats(positions),
        "correlations": compute_correlations(positions),
        "phase_breakdown": phase_df.to_dict(orient="records"),
        "game_tactical_counts": tactical_df.to_dict(orient="records"),
        "n_cpl_outliers": int(len(outliers_df)),
    }
    stats_path = DATA_PROCESSED / "statistical_findings.json"
    stats_path.write_text(json.dumps(stats_payload, indent=2), encoding="utf-8")
    print(f"  Statistical findings saved to {stats_path}")

    fig_paths = generate_all_figures(positions, game_summary, critical, validation)
    print(f"  Generated {len(fig_paths)} figures and SVG board diagrams in reports/figures/")

    # Save all validation + summary as JSON for the dashboard
    combined = {
        "meta": meta,
        "validation": validation,
        "clocks": clocks,
        "game_summary": game_summary.to_dict(orient="records"),
        "player_totals": totals.to_dict(orient="records"),
    }
    combined_path = DATA_PROCESSED / "analysis_summary.json"
    combined_path.write_text(json.dumps(combined, indent=2, default=str), encoding="utf-8")
    print(f"  Combined summary saved to {combined_path}")

    elapsed = time.time() - start
    print(f"\n=== Pipeline complete in {elapsed:.1f} seconds ===")
    print(f"All outputs in: {DATA_PROCESSED}")


if __name__ == "__main__":
    main()
