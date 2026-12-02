import argparse
import csv

from dataclasses import dataclass
from collections.abc import Iterator, Sequence
from pathlib import Path
from time import perf_counter
from benchmark.positions import (
    BenchmarkPosition,
    POSITIONS,
    TACTICAL_PUZZLES,
    ENDGAME_PUZZLES,
    MATE_PUZZLES
)

from benchmark.configurations import (
    ExperimentConfig,
    CONFIGURATIONS,
    AI_DEPTHS,
    STOCKFISH_DEPTH,
    STOCKFISH_THREADS,
    STOCKFISH_HASH_MB,
    REPETITIONS,
    get_configuration
)

from benchmark.stockfish import (
    StockfishEngine,
    CachedStockfishEngine,
    compare_with_stockfish
)

DEFAULT_OUTPUT = (
    Path(__file__).resolve().parent
    / "results"
    / "benchmark_results.csv"
)

PUZZLE_SOLUTIONS = {
    f"{prefix}{index:02d}": puzzle["moves"][1]
    for prefix, puzzles in [
        ("TA", TACTICAL_PUZZLES),
        ("EG", ENDGAME_PUZZLES),
        ("MT", MATE_PUZZLES)
    ]
    for index, puzzle in enumerate(puzzles, start=1)
}

# ==========================================
# Experiment Job
# ==========================================

@dataclass(frozen=True)
class ExperimentJob:
    position: BenchmarkPosition
    config: ExperimentConfig
    depth: int
    repetition: int

    @property
    def id(self) -> str:
        return (
            f"{self.position.id}-"
            f"{self.config.id}-"
            f"D{self.depth}-"
            f"R{self.repetition}"
        )

# ==========================================
# Experiment Generation
# ==========================================

def generate_experiments(
    positions: Sequence[BenchmarkPosition] = POSITIONS,
    configurations: Sequence[ExperimentConfig] = CONFIGURATIONS,
    depths: Sequence[int] | None = None,
    repetitions: int = REPETITIONS
) -> Iterator[ExperimentJob]:

    if repetitions < 1:
        raise ValueError("Repetitions must be at least 1")

    if depths is not None:
        if not depths or any(depth < 1 for depth in depths):
            raise ValueError("Search depths must be positive")

    for repetition in range(1, repetitions + 1):

        for position in positions:

            for config in configurations:

                allowed_depths = config.get_search_depths()

                for depth in allowed_depths:

                    if depths is not None and depth not in depths:
                        continue

                    yield ExperimentJob(
                        position=position,
                        config=config,
                        depth=depth,
                        repetition=repetition
                    )

# ==========================================
# Individual Experiment Execution
# ==========================================

def run_experiment(
    job: ExperimentJob,
    stockfish: StockfishEngine,
    stockfish_depth: int = STOCKFISH_DEPTH
) -> dict:

    board = job.position.get_board()
    original_fen = board.fen()

    result = compare_with_stockfish(
        board=board,
        stockfish=stockfish,
        ai_depth=job.depth,
        stockfish_depth=stockfish_depth,
        **job.config.get_search_kwargs()
    )

    if result is None:
        raise RuntimeError(
            f"Experiment {job.id} returned no result"
        )

    if result["fen"] != original_fen or board.fen() != original_fen:
        raise RuntimeError(
            f"Experiment {job.id} changed the board state"
        )

    expected_move = PUZZLE_SOLUTIONS.get(
        job.position.id
    )

    puzzle_move_match = (
        result["ai_move"] == expected_move
        if expected_move is not None
        else None
    )

    return {
        "experiment_id": job.id,
        "position_id": job.position.id,
        "position_name": job.position.name,
        "category": job.position.category,
        "source": job.position.source,
        "source_url": job.position.source_url,
        "expected_mate_in": job.position.expected_mate_in,
        "expected_move": expected_move,
        "puzzle_move_match": puzzle_move_match,
        "config_id": job.config.id,
        "config_name": job.config.name,
        "repetition": job.repetition,
        **result
    }

# ==========================================
# Progress Reporting
# ==========================================

def report_progress(
    completed: int,
    total: int,
    start_time: float,
    job: ExperimentJob
) -> None:

    elapsed = perf_counter() - start_time
    percentage = completed / total * 100

    print(
        f"[{completed:4}/{total}] "
        f"{percentage:6.2f}% | "
        f"{job.id} | "
        f"Elapsed: {elapsed:.2f}s",
        flush=True
    )

# ==========================================
# Benchmark Execution and CSV Export
# ==========================================

def run_benchmark(
    jobs: Sequence[ExperimentJob],
    output_path: Path = DEFAULT_OUTPUT,
    stockfish_depth: int = STOCKFISH_DEPTH,
    progress_every: int = 25
) -> dict:

    if not jobs:
        raise ValueError("No experiments to execute")

    if stockfish_depth < 1:
        raise ValueError("Stockfish depth must be positive")

    if progress_every < 1:
        raise ValueError("Progress interval must be positive")

    output_path = Path(output_path)

    if output_path.exists():
        raise FileExistsError(
            f"Output file already exists: {output_path}"
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    total = len(jobs)

    print("=" * 60)
    print("Chess AI Experimental Benchmark")
    print("=" * 60)
    print(f"Total experiments: {total}")
    print(f"Stockfish depth: {stockfish_depth}")
    print(f"Stockfish threads: {STOCKFISH_THREADS}")
    print(f"Stockfish hash: {STOCKFISH_HASH_MB} MiB")
    print(f"Output: {output_path}")
    print("=" * 60)

    stockfish = CachedStockfishEngine(
        threads=STOCKFISH_THREADS,
        hash_mb=STOCKFISH_HASH_MB
    )

    start_time = perf_counter()
    completed = 0

    try:
        engine_info = stockfish.get_engine_info()

        print(
            f"Reference engine: "
            f"{engine_info.get('name', 'Unknown')}"
        )

        with output_path.open(
            mode="x",
            newline="",
            encoding="utf-8"
        ) as csv_file:

            writer = None

            for job in jobs:

                result = run_experiment(
                    job=job,
                    stockfish=stockfish,
                    stockfish_depth=stockfish_depth
                )

                result["stockfish_name"] = engine_info.get(
                    "name", "Unknown"
                )

                result["stockfish_threads"] = STOCKFISH_THREADS
                result["stockfish_hash_mb"] = STOCKFISH_HASH_MB

                # Create CSV header using the first result
                if writer is None:
                    writer = csv.DictWriter(
                        csv_file,
                        fieldnames=list(result.keys())
                    )

                    writer.writeheader()

                # Save the experimental result
                writer.writerow(result)
                csv_file.flush()

                completed += 1

                # Report first, periodic, and final progress
                if (
                    completed == 1
                    or completed % progress_every == 0
                    or completed == total
                ):
                    report_progress(
                        completed,
                        total,
                        start_time,
                        job
                    )

        elapsed = perf_counter() - start_time

        cache_stats = stockfish.cache_info()

        print("\nBenchmark Summary")
        print("-" * 60)
        print(f"Completed experiments: {completed}/{total}")
        print(f"Total elapsed time: {elapsed:.2f}s")
        print(f"Stockfish requests: {cache_stats['total_requests']}")
        print(f"Stockfish searches: {cache_stats['total_misses']}")
        print(f"Cached evaluations: {cache_stats['total_hits']}")
        print(f"Cache hit rate: {cache_stats['hit_rate']:.2%}")
        print(f"Results saved to: {output_path}")

        return {
            "completed": completed,
            "total": total,
            "elapsed": elapsed,
            "output_path": str(output_path),
            "cache_stats": cache_stats
        }

    finally:
        stockfish.close()


# ==========================================
# Command-Line Arguments
# ==========================================

def positive_int(value: str) -> int:

    number = int(value)

    if number < 1:
        raise argparse.ArgumentTypeError(
            "Value must be a positive integer"
        )

    return number


def parse_arguments(
    argv: Sequence[str] | None = None
) -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description=(
            "Benchmark chess search algorithms "
            "against Stockfish."
        )
    )

    parser.add_argument(
        "--configs",
        nargs="+",
        type=str.upper,
        choices=[config.id for config in CONFIGURATIONS],
        default=None,
        help="Experimental configurations to execute"
    )

    parser.add_argument(
        "--positions",
        nargs="+",
        type=str.upper,
        choices=[position.id for position in POSITIONS],
        default=None,
        help="Individual benchmark positions"
    )

    parser.add_argument(
        "--categories",
        nargs="+",
        type=str.lower,
        choices=[
            "opening",
            "middlegame",
            "tactical",
            "endgame",
            "mate"
        ],
        default=None,
        help="Benchmark position categories"
    )

    parser.add_argument(
        "--depths",
        nargs="+",
        type=int,
        choices=AI_DEPTHS,
        default=None,
        help="AI search depths"
    )

    parser.add_argument(
        "--stockfish-depth",
        type=positive_int,
        default=STOCKFISH_DEPTH,
        help="Stockfish reference search depth"
    )

    parser.add_argument(
        "--repetitions",
        type=positive_int,
        default=REPETITIONS,
        help="Number of repetitions"
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output CSV file"
    )

    parser.add_argument(
        "--progress-every",
        type=positive_int,
        default=25,
        help="Progress reporting interval"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview workload without executing searches"
    )

    return parser.parse_args(argv)

# ==========================================
# Main Entry Point
# ==========================================

def main(
    argv: Sequence[str] | None = None
) -> None:

    args = parse_arguments(argv)

    # Select benchmark positions
    positions = [
        position
        for position in POSITIONS
        if (
            args.positions is None
            or position.id in args.positions
        )
        and (
            args.categories is None
            or position.category in args.categories
        )
    ]

    # Select experimental configurations
    configurations = (
        [
            get_configuration(config_id)
            for config_id in dict.fromkeys(args.configs)
        ]
        if args.configs is not None
        else CONFIGURATIONS
    )

    # Generate experimental workload
    jobs = list(
        generate_experiments(
            positions=positions,
            configurations=configurations,
            depths=args.depths,
            repetitions=args.repetitions
        )
    )

    if not jobs:
        raise SystemExit(
            "No experiments match the selected options."
        )

    # Preview the experiment without executing it
    if args.dry_run:

        print("Benchmark Workload Preview")
        print("=" * 45)

        print(f"Positions: {len(positions)}")
        print(f"Configurations: {len(configurations)}")
        print(f"Repetitions: {args.repetitions}")
        print(f"Stockfish depth: {args.stockfish_depth}")
        print(f"Total experiments: {len(jobs)}")

        print("\nConfiguration Distribution")

        for config in configurations:

            count = sum(
                job.config.id == config.id
                for job in jobs
            )

            print(f"  {config.id}: {count}")

        print("\nDepth Distribution")

        for depth in sorted({job.depth for job in jobs}):

            count = sum(
                job.depth == depth
                for job in jobs
            )

            print(f"  Depth {depth}: {count}")

        print("\nFirst five experiment IDs")

        for job in jobs[:5]:
            print(f"  {job.id}")

        print("\nDry run completed. No searches executed.")

        return

    # Execute the benchmark
    run_benchmark(
        jobs=jobs,
        output_path=args.output,
        stockfish_depth=args.stockfish_depth,
        progress_every=args.progress_every
    )


if __name__ == "__main__":
    main()