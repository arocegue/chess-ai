"""Summarize benchmark CSVs and compare successive engine configurations.

Run from the repository root: python -m benchmark.metrics --input PATH
No Stockfish process is started. Times are reported in milliseconds.
"""

import argparse
import csv
from collections import defaultdict
from functools import lru_cache
from math import isfinite
from pathlib import Path
from statistics import mean, median, stdev

RESULTS_DIR = Path(__file__).resolve().parent / "results"
DEFAULT_INPUT = RESULTS_DIR / "benchmark_results.csv"
CATEGORY_ORDER = ("all", "opening", "middlegame", "tactical", "endgame", "mate")
CONFIG_PAIRS = (("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("A", "E"))
REQUIRED_FIELDS = {
    "experiment_id", "position_id", "category", "fen", "config_id",
    "ai_depth", "repetition", "ai_move", "ai_score", "ai_nodes",
    "ai_qnodes", "ai_cutoffs", "ai_time", "centipawn_loss", "move_agreement",
    "expected_move", "puzzle_move_match", "expected_mate_in",
    "stockfish_depth", "stockfish_name", "stockfish_threads", "stockfish_hash_mb",
}


def parse_bool(value: str) -> bool | None:
    if value == "":
        return None
    if value == "True":
        return True
    if value == "False":
        return False
    raise ValueError(f"Invalid Boolean CSV value: {value!r}")


def optional_int(value: str) -> int | None:
    return None if value == "" else int(value)


def read_results(path: Path) -> list[dict]:
    """Load and type-convert the raw CSV; reject mixed reference settings."""
    rows = []
    seen_ids = set()
    seen_jobs = set()
    position_metadata = {}
    reference_settings = set()

    with Path(path).open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_FIELDS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")

        for line_number, raw in enumerate(reader, start=2):
            try:
                if None in raw or any(raw[k] is None for k in REQUIRED_FIELDS):
                    raise ValueError("Malformed CSV row")
                row = dict(raw)
                for key in ("ai_depth", "repetition", "ai_nodes", "ai_qnodes",
                            "ai_cutoffs", "ai_score", "stockfish_depth",
                            "stockfish_threads", "stockfish_hash_mb"):
                    row[key] = int(raw[key])
                row["ai_time"] = float(raw["ai_time"])
                for key in ("centipawn_loss", "expected_mate_in"):
                    row[key] = optional_int(raw[key])
                for key in ("move_agreement", "puzzle_move_match"):
                    row[key] = parse_bool(raw[key])

                if not all(row[k] for k in ("experiment_id", "position_id", "fen",
                                             "ai_move", "stockfish_name")):
                    raise ValueError("Missing required result value")
                if row["category"] not in CATEGORY_ORDER[1:]:
                    raise ValueError("Unknown category")
                if row["config_id"] not in "ABCDE" or len(row["config_id"]) != 1:
                    raise ValueError("Unknown configuration")
                if min(row[k] for k in ("ai_depth", "repetition", "stockfish_depth",
                                        "stockfish_threads", "stockfish_hash_mb")) < 1:
                    raise ValueError("Depths, repetitions and reference settings must be positive")
                if not isfinite(row["ai_time"]) or row["ai_time"] < 0:
                    raise ValueError("Invalid AI time")
                if row["ai_nodes"] < 1 or min(row["ai_qnodes"], row["ai_cutoffs"]) < 0:
                    raise ValueError("Invalid node or cutoff count")
                if row["move_agreement"] is None:
                    raise ValueError("Missing move agreement")
                if row["centipawn_loss"] is not None and row["centipawn_loss"] < 0:
                    raise ValueError("Negative centipawn loss")
                is_puzzle = row["category"] in ("tactical", "endgame", "mate")
                if is_puzzle != bool(row["expected_move"]):
                    raise ValueError("Missing or unexpected puzzle solution")
                if is_puzzle:
                    if row["puzzle_move_match"] is not (row["ai_move"] == row["expected_move"]):
                        raise ValueError("Inconsistent puzzle agreement")
                elif row["puzzle_move_match"] is not None:
                    raise ValueError("Unexpected puzzle agreement")
                if row["category"] == "mate":
                    if row["expected_mate_in"] not in (1, -1, 2, -2):
                        raise ValueError("Invalid expected mate distance")
                elif row["expected_mate_in"] is not None:
                    raise ValueError("Unexpected mate distance")

                job = (row["position_id"], row["config_id"], row["ai_depth"], row["repetition"])
                if row["experiment_id"] in seen_ids or job in seen_jobs:
                    raise ValueError("Duplicate experiment")
                seen_ids.add(row["experiment_id"])
                seen_jobs.add(job)
                metadata = (row["category"], row["fen"], row["expected_move"], row["expected_mate_in"])
                if position_metadata.setdefault(row["position_id"], metadata) != metadata:
                    raise ValueError("Inconsistent position metadata")
                reference_settings.add(tuple(row[k] for k in (
                    "stockfish_name", "stockfish_depth", "stockfish_threads", "stockfish_hash_mb"
                )))
                rows.append(row)
            except (ValueError, TypeError) as error:
                raise ValueError(f"CSV line {line_number}: {error}") from error

    if not rows:
        raise ValueError("No benchmark results found")
    if len(reference_settings) != 1:
        raise ValueError("Mixed Stockfish settings: analyze each reference setting separately")
    return rows


def can_force_mate(board, attacker: bool, plies: int) -> bool:
    """Independent bounded AND/OR search; no engine evaluation or pruning heuristic."""
    if board.is_checkmate():
        return board.turn != attacker
    if plies <= 0 or board.is_game_over():
        return False
    attacker_turn = board.turn == attacker
    for move in list(board.legal_moves):
        board.push(move)
        try:
            result = can_force_mate(board, attacker, plies - 1)
        finally:
            board.pop()
        if attacker_turn and result:
            return True
        if not attacker_turn and not result:
            return False
    return not attacker_turn


@lru_cache(maxsize=None)
def verify_mate_move(fen: str, move_uci: str, expected_mate_in: int) -> bool:
    """Does the selected move force mate within the known optimal distance?"""
    import chess

    board = chess.Board(fen)
    attacker = board.turn
    if not board.is_valid() or board.is_game_over():
        raise ValueError("Invalid forced-mate board")
    if (expected_mate_in > 0) != attacker:
        raise ValueError("Mate score has incorrect color perspective")
    move = chess.Move.from_uci(move_uci)
    if move not in board.legal_moves:
        raise ValueError(f"Illegal AI move in mate position: {move_uci}")
    board.push(move)
    return can_force_mate(board, attacker, 2 * abs(expected_mate_in) - 2)


def group_by_position(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["position_id"]].append(row)
    return groups


def position_average(rows, field, transform=lambda x: x):
    """Each position has equal weight, even with unequal repetition counts."""
    averages = []
    for group in group_by_position(rows).values():
        values = [transform(row[field]) for row in group if row[field] is not None]
        if values:
            averages.append(mean(values))
    return mean(averages) if averages else None


def position_median_times(rows):
    return [median(row["ai_time"] * 1000 for row in group)
            for group in group_by_position(rows).values()]


def summarize_group(rows: list[dict], category: str) -> dict:
    groups = group_by_position(rows)
    time_medians = position_median_times(rows)
    within_position_sd = [stdev(r["ai_time"] * 1000 for r in group)
                          for group in groups.values() if len(group) >= 2]
    cpl_rows = [row for row in rows if row["centipawn_loss"] is not None]
    puzzle_rows = [row for row in rows if row["puzzle_move_match"] is not None]
    mate_rows = [dict(row, forced_mate_match=verify_mate_move(
        row["fen"], row["ai_move"], row["expected_mate_in"]))
        for row in rows if row["expected_mate_in"] is not None]
    first = rows[0]
    return {
        "config_id": first["config_id"], "ai_depth": first["ai_depth"],
        "category": category, "stockfish_depth": first["stockfish_depth"],
        "position_count": len(groups), "run_count": len(rows),
        "min_repetitions": min(map(len, groups.values())),
        "max_repetitions": max(map(len, groups.values())),
        "mean_ai_nodes": position_average(rows, "ai_nodes"),
        "mean_ai_qnodes": position_average(rows, "ai_qnodes"),
        "mean_ai_cutoffs": position_average(rows, "ai_cutoffs"),
        "mean_ai_time_ms": position_average(rows, "ai_time", lambda x: x * 1000),
        "mean_position_median_time_ms": mean(time_medians),
        "median_position_median_time_ms": median(time_medians),
        "mean_within_position_time_sd_ms": mean(within_position_sd) if within_position_sd else None,
        "time_sd_position_count": len(within_position_sd),
        "mean_cpl": position_average(cpl_rows, "centipawn_loss"),
        "cpl_valid_runs": len(cpl_rows), "cpl_excluded_runs": len(rows) - len(cpl_rows),
        "cpl_position_count": len(group_by_position(cpl_rows)),
        "stockfish_agreement_pct": position_average(rows, "move_agreement", lambda x: 100 * x),
        "puzzle_first_move_match_pct": position_average(puzzle_rows, "puzzle_move_match", lambda x: 100 * x),
        "puzzle_run_count": len(puzzle_rows), "puzzle_position_count": len(group_by_position(puzzle_rows)),
        "forced_mate_accuracy_pct": position_average(mate_rows, "forced_mate_match", lambda x: 100 * x),
        "mate_run_count": len(mate_rows), "mate_position_count": len(group_by_position(mate_rows)),
    }


def summarize_results(rows: list[dict]) -> list[dict]:
    """One summary for each configuration/depth, overall and per category."""
    groups = defaultdict(list)
    for row in rows:
        groups[(row["config_id"], row["ai_depth"])].append(row)
    summaries = []
    for key in sorted(groups):
        group = groups[key]
        for category in CATEGORY_ORDER:
            subset = group if category == "all" else [r for r in group if r["category"] == category]
            if subset:
                summaries.append(summarize_group(subset, category))
    return summaries


def compare_configurations(rows: list[dict]) -> list[dict]:
    """Compare only matching position/depth/repetition jobs, never unrelated averages."""
    index = defaultdict(dict)
    for row in rows:
        index[(row["config_id"], row["ai_depth"])][(row["position_id"], row["repetition"])] = row
    comparisons = []
    for before, after in CONFIG_PAIRS:
        for depth in sorted({r["ai_depth"] for r in rows}):
            a = index.get((before, depth), {})
            b = index.get((after, depth), {})
            keys = sorted(a.keys() & b.keys())
            if not keys:
                continue
            left, right = [a[k] for k in keys], [b[k] for k in keys]
            nodes_a = position_average(left, "ai_nodes")
            nodes_b = position_average(right, "ai_nodes")
            time_a = mean(position_median_times(left))
            time_b = mean(position_median_times(right))
            paired_cpl = [dict(a[k], cpl_improvement=a[k]["centipawn_loss"] - b[k]["centipawn_loss"])
                          for k in keys if a[k]["centipawn_loss"] is not None
                          and b[k]["centipawn_loss"] is not None]
            score_pairs = [dict(a[k], same_score=a[k]["ai_score"] == b[k]["ai_score"]) for k in keys]
            comparisons.append({
                "before_config": before, "after_config": after, "ai_depth": depth,
                "matched_positions": len(group_by_position(left)), "matched_runs": len(keys),
                "before_runs": len(a), "after_runs": len(b),
                "mean_nodes_before": nodes_a, "mean_nodes_after": nodes_b,
                "main_node_reduction_pct": 100 * (nodes_a - nodes_b) / nodes_a,
                "mean_qnodes_before": position_average(left, "ai_qnodes"),
                "mean_qnodes_after": position_average(right, "ai_qnodes"),
                "mean_median_time_before_ms": time_a, "mean_median_time_after_ms": time_b,
                "speedup": time_a / time_b if time_b > 0 else None,
                "mean_cpl_improvement_cp": position_average(paired_cpl, "cpl_improvement"),
                "paired_cpl_runs": len(paired_cpl),
                "paired_cpl_positions": len(group_by_position(paired_cpl)),
                "score_agreement_pct": position_average(score_pairs, "same_score", lambda x: 100 * x)
                if (before, after) in (("A", "B"), ("B", "C")) else None,
            })
    return comparisons


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError("Cannot export an empty summary")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, help="Summary CSV destination")
    parser.add_argument("--comparisons-output", type=Path, help="Paired comparison CSV destination")
    args = parser.parse_args(argv)
    path = args.input
    prefix = "" if path.stem == "benchmark_results" else path.stem + "_"
    output = args.output or path.with_name(prefix + "summary_results.csv")
    comparisons_output = args.comparisons_output or path.with_name(prefix + "comparison_results.csv")
    rows = read_results(path)
    summaries = summarize_results(rows)
    comparisons = compare_configurations(rows)
    destinations = [output] + ([comparisons_output] if comparisons else [])
    if len({p.resolve() for p in destinations}) != len(destinations):
        raise ValueError("Output paths must be different")
    for destination in destinations:
        if destination.exists():
            raise FileExistsError(f"Output file already exists: {destination}")
    write_csv(output, summaries)
    if comparisons:
        write_csv(comparisons_output, comparisons)
    print(f"Raw runs: {len(rows)}")
    print(f"Unique positions: {len(group_by_position(rows))}")
    print(f"Summary rows: {len(summaries)}")
    print(f"Comparison rows: {len(comparisons)}")
    print(f"Summary saved to: {output}")
    if comparisons:
        print(f"Comparisons saved to: {comparisons_output}")
    else:
        print("No matching configuration pairs; comparison file not created.")


if __name__ == "__main__":
    main()
