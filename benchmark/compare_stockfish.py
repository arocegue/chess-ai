"""Optional matched-nominal-depth experiment. Run as benchmark.compare_stockfish.
Reuses original AI results; collects fresh uncached Stockfish analyses.
Outputs are isolated from the main experiment. Times are descriptive, not
controlled speedups: AI is timed internally, Stockfish wall time includes UCI.
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from time import perf_counter

RESULTS = Path(__file__).resolve().parent / 'results'
PILOT_IDS = ('OP01', 'OP02', 'MG03', 'MG04', 'TA01', 'TA02',
             'EG01', 'EG02', 'MT03', 'MT04')
CONFIGS = {'A': 'Minimax', 'B': 'Alpha-Beta', 'C': '+ Move ordering',
           'D': '+ Positional evaluation', 'E': '+ Quiescence'}
DEPTHS = range(1, 6)
REPS = range(1, 4)
RAW_FIELDS = ('position_id', 'position_name', 'category', 'turn', 'fen',
              'depth', 'repetition', 'stockfish_move', 'stockfish_nodes',
              'stockfish_time_s', 'stockfish_wall_time_s', 'stockfish_reported_depth',
              'stockfish_name', 'stockfish_threads', 'stockfish_hash_mb')


def read_ai(path, pilot):
    """Validate the original input and select an exact, complete workload."""
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    selected = [r for r in rows if not pilot or r['position_id'] in PILOT_IDS]
    positions, indexed = {}, {}
    for r in selected:
        pid = r['position_id']
        meta = {k: r[k] for k in ('position_id', 'position_name', 'category', 'turn', 'fen')}
        if positions.setdefault(pid, meta) != meta:
            raise ValueError(f'Inconsistent metadata: {pid}')
        key = (pid, r['config_id'], int(r['ai_depth']), int(r['repetition']))
        if key in indexed:
            raise ValueError(f'Duplicate AI result: {key}')
        if (r['stockfish_name'], int(r['stockfish_threads']), int(r['stockfish_hash_mb']), int(r['stockfish_depth'])) != ('Stockfish 19', 1, 16, 12):
            raise ValueError('Input is not the original Stockfish 19, depth-12 benchmark')
        t, n = float(r['ai_time']), int(r['ai_nodes'])
        if not math.isfinite(t) or t <= 0 or n <= 0:
            raise ValueError(f'Invalid AI measurement: {key}')
        indexed[key] = r
    if (pilot and set(positions) != set(PILOT_IDS)) or (not pilot and len(positions) != 40):
        raise ValueError('Missing benchmark positions')
    expected = {(pid, c, d, rep) for pid in positions for c in CONFIGS
                for d in DEPTHS if c != 'A' or d <= 3 for rep in REPS}
    if set(indexed) != expected:
        raise ValueError('AI results do not contain exactly the expected configurations, depths and repetitions')
    return positions, indexed


def collect(positions, engine, board_factory, path):
    """Collect Stockfish data using the original, non-caching wrapper."""
    info = engine.get_engine_info()
    if info.get('name') != 'Stockfish 19':
        raise ValueError(f"Expected Stockfish 19, got {info.get('name')!r}")
    results = {}
    total = len(positions) * len(DEPTHS) * len(REPS)
    with Path(path).open('x', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=RAW_FIELDS)
        writer.writeheader()
        for rep in REPS:
            for pid, meta in positions.items():
                for depth in DEPTHS:
                    board = board_factory(meta['fen'])
                    start = perf_counter()
                    # StockfishEngine.analyse_position uses game=object() to
                    # reset the engine between independent searches.
                    result = engine.analyse_position(board, depth=depth)
                    wall = perf_counter() - start
                    if result is None or not result.get('best_move'):
                        raise RuntimeError(f'No Stockfish move: {pid}, depth {depth}, rep {rep}')
                    if board.fen() != meta['fen']:
                        raise RuntimeError(f'Board changed: {pid}')
                    board.parse_uci(result['best_move'])
                    if result.get('nodes') is None or result.get('time') is None or result.get('depth') is None:
                        raise RuntimeError('Stockfish did not report required search statistics')
                    nodes, seconds = int(result['nodes']), float(result['time'])
                    reported_depth = int(result['depth'])
                    if nodes < 0 or not math.isfinite(seconds) or seconds < 0 or reported_depth < 1 or reported_depth > depth:
                        raise RuntimeError(f'Invalid Stockfish statistics: {pid}, depth {depth}')
                    row = {**meta, 'depth': depth, 'repetition': rep,
                           'stockfish_move': result['best_move'], 'stockfish_nodes': nodes,
                           'stockfish_time_s': seconds, 'stockfish_wall_time_s': wall,
                           'stockfish_reported_depth': reported_depth,
                           'stockfish_name': info['name'], 'stockfish_threads': 1,
                           'stockfish_hash_mb': 16}
                    writer.writerow(row)
                    f.flush()
                    results[pid, depth, rep] = row
                    n = len(results)
                    if n == 1 or n % 25 == 0 or n == total:
                        print(f'[{n}/{total}] {pid} D{depth} R{rep}', flush=True)
    return results


def summarize(positions, ai, sf):
    """Equal position weighting; median of repeated timings within position."""
    output = []
    for c in CONFIGS:
        for d in DEPTHS:
            if c == 'A' and d > 3:
                continue
            per_position = []
            for pid in positions:
                a = [ai[pid, c, d, r] for r in REPS]
                s = [sf[pid, d, r] for r in REPS]
                per_position.append({
                    'ai_median_ms': median(float(x['ai_time']) * 1000 for x in a),
                    'sf_internal_median_ms': median(x['stockfish_time_s'] * 1000 for x in s),
                    'sf_wall_median_ms': median(x['stockfish_wall_time_s'] * 1000 for x in s),
                    'ai_nodes': mean(int(x['ai_nodes']) for x in a),
                    'sf_nodes': mean(x['stockfish_nodes'] for x in s),
                    'matched_depth_agreement_pct': 100 * mean(x['ai_move'] == y['stockfish_move'] for x, y in zip(a, s)),
                    'depth12_agreement_pct': 100 * mean(x['move_agreement'] == 'True' for x in a),
                    'sf_reported_requested_depth_pct': 100 * mean(x['stockfish_reported_depth'] == d for x in s),
                })
            output.append({'config_id': c, 'depth': d, 'position_count': len(positions),
                           'paired_run_count': len(positions)*len(REPS),
                           **{k: mean(p[k] for p in per_position) for k in per_position[0]}})
    return output


def plot(rows, folder):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    specs = [('01_matched_depth_time', 'ai_median_ms', 'sf_internal_median_ms', 'Search time (ms)', True),
             ('02_matched_depth_nodes', 'ai_nodes', 'sf_nodes', 'Mean reported nodes', True),
             ('03_matched_depth_agreement', 'matched_depth_agreement_pct', None, 'Exact move agreement (%)', False)]
    styles = ['-', '--', '-.', ':', '-']
    markers = ['o', 'x', '^', 's', 'D']
    for name, ai_field, sf_field, ylabel, log in specs:
        fig, ax = plt.subplots(figsize=(8.5, 5.2), layout='constrained')
        for i, (c, label) in enumerate(CONFIGS.items()):
            group = [r for r in rows if r['config_id'] == c]
            ys = [r[ai_field] for r in group]
            ax.plot([r['depth'] for r in group], [v if not log or v > 0 else math.nan for v in ys],
                    linestyle=styles[i], marker=markers[i], markerfacecolor='none', label=f'{c}: {label}', linewidth=2)
        if sf_field:
            group = [r for r in rows if r['config_id'] == 'E']
            ax.plot([r['depth'] for r in group], [r[sf_field] if r[sf_field] > 0 else math.nan for r in group],
                    color='black', linestyle='--', marker='P', linewidth=2, label='Stockfish 19')
            if ai_field == 'ai_median_ms':
                ax.plot([r['depth'] for r in group], [r['sf_wall_median_ms'] for r in group],
                        color='gray', linestyle=':', marker='P', label='Stockfish UCI wall time')
        ax.set(xlabel='Requested nominal search depth (plies)', ylabel=ylabel,
               title=f'{ylabel} at matched nominal depths ({rows[0]["position_count"]} positions)', xticks=list(DEPTHS))
        if log:
            ax.set_yscale('log')
        else:
            ax.set_ylim(0, 105)
        ax.grid(axis='y', alpha=.25)
        ax.legend(fontsize=8)
        note = {'01_matched_depth_time': 'AI internal time vs. Stockfish reported time and UCI wall time; zero reported times omitted.',
                '02_matched_depth_nodes': 'Node-count conventions and effective search depth differ by engine.',
                '03_matched_depth_agreement': 'Stockfish depth matches AI nominal depth; coincident results may overlap.'}[name]
        fig.text(.5, .01, note, ha='center', fontsize=8)
        fig.get_layout_engine().set(rect=(0, .05, 1, .95))
        fig.savefig(folder / f'{name}.png', dpi=220)
        plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=RESULTS / 'benchmark_results.csv')
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument('--pilot', action='store_true', help='10 previously tested positions')
    scope.add_argument('--full', action='store_true', help='All 40 positions')
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    folder = args.output_dir or RESULTS / 'experiment2' / ('pilot' if args.pilot else 'full')
    positions, ai = read_ai(args.input, args.pilot)
    print(f'Positions: {len(positions)}; AI runs reused: {len(ai)}; new Stockfish searches: {len(positions)*15}')
    if args.dry_run:
        return
    # Import only for real runs, so preview works without Stockfish installed.
    import chess
    from benchmark.stockfish import StockfishEngine
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    engine = StockfishEngine(threads=1, hash_mb=16)
    try:
        sf = collect(positions, engine, chess.Board, folder / 'stockfish_runs.csv')
    finally:
        engine.close()
    rows = summarize(positions, ai, sf)
    with (folder / 'matched_depth_summary.csv').open('x', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot(rows, folder)
    print(f'New Stockfish searches: {len(sf)}; summary rows: {len(rows)}')
    print(f'Elapsed: {perf_counter()-start:.2f}s; output: {folder}')
    print('E: depth | AI ms | SF internal ms | SF UCI wall ms | matched agreement | depth-12 agreement')
    for r in rows:
        if r['config_id'] == 'E':
            print(f"{r['depth']:>8} | {r['ai_median_ms']:>8.3f} | {r['sf_internal_median_ms']:>14.3f} | {r['sf_wall_median_ms']:>14.3f} | {r['matched_depth_agreement_pct']:>6.1f}% | {r['depth12_agreement_pct']:>6.1f}%")


if __name__ == '__main__':
    main()
