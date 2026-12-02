"""Generate chess AI benchmark figures from the aggregate CSV exports.
Run: python -m benchmark.visualize
Requires matplotlib; no Stockfish process or search is launched.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / 'results'
CONFIGS = {
    'A': 'Minimax', 'B': 'Alpha-Beta', 'C': '+ Move ordering',
    'D': '+ Positional evaluation', 'E': '+ Quiescence',
}
CATEGORIES = ('opening', 'middlegame', 'tactical', 'endgame', 'mate')
# Wide solid lines behind thin patterned lines keep coincident curves visible.
LINE_STYLES = {
    'A': dict(color='C0', linestyle='-', marker='o', linewidth=3.8, markersize=9),
    'B': dict(color='C1', linestyle='--', marker='x', linewidth=1.8, markersize=6),
    'C': dict(color='C2', linestyle='-.', marker='^', linewidth=1.8, markersize=7),
    'D': dict(color='C3', linestyle='-', marker='s', linewidth=3.5, markersize=9),
    'E': dict(color='C4', linestyle=':', marker='D', linewidth=1.8, markersize=5),
}


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError(f'No rows in {path}')
    return rows


def number(row, field):
    value = row[field]
    result = float(value) if value.strip() else math.nan
    if not math.isnan(result) and not math.isfinite(result):
        raise ValueError(f'Non-finite value for {field}')
    return result


def make_figure(title, ylabel, xlabel='AI search depth (plies)'):
    fig, ax = plt.subplots(figsize=(8.4, 5.1), layout='constrained')
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.grid(True, axis='y', alpha=.25)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, folder, name, formats):
    for extension in formats:
        path = folder / f'{name}.{extension}'
        fig.savefig(path, dpi=300, bbox_inches='tight')
        print(f'Saved {path}')
    plt.close(fig)


def lines(rows, field, title, ylabel, *, log=False, percent=False, category='all'):
    fig, ax = make_figure(title, ylabel)
    for config, label in CONFIGS.items():
        selected = sorted((r for r in rows if r['config_id'] == config and r['category'] == category), key=lambda r: int(r['ai_depth']))
        if not selected:
            continue
        x = [int(r['ai_depth']) for r in selected]
        y = [number(r, field) for r in selected]
        if log and any(v <= 0 for v in y if math.isfinite(v)):
            raise ValueError(f'Log scale requires positive {field}')
        ax.plot(x, y, **LINE_STYLES[config], markerfacecolor='none',
                markeredgewidth=1.5, label=f'{config}: {label}')
    ax.set_xticks(range(1, 6))
    if log:
        ax.set_yscale('log')
    if percent:
        ax.set_ylim(0, 105)
    ax.legend(fontsize=8, loc='best')
    if field in ('mean_cpl', 'stockfish_agreement_pct'):
        fig.text(.5, .005, 'Coincident values overlap; line styles distinguish configurations. A was tested only at depths 1–3.',
                 ha='center', fontsize=8)
        fig.get_layout_engine().set(rect=(0, .04, 1, .96))
    return fig


def forced_mate_accuracy(rows):
    # Combine identical results only when the actual data supports that choice.
    values = {c: {int(r['ai_depth']): number(r, 'forced_mate_accuracy_pct')
                  for r in rows if r['config_id'] == c and r['category'] == 'mate'}
              for c in CONFIGS}
    expected = {c: set(range(1, 4 if c == 'A' else 6)) for c in CONFIGS}
    complete = all(set(values[c]) == expected[c] for c in CONFIGS)
    identical = complete and all(
        math.isfinite(values['B'][d]) and all(
            values[c][d] == values['B'][d] for c in CONFIGS if d in values[c])
        for d in range(1, 6))
    if not identical:
        return lines(rows, 'forced_mate_accuracy_pct', 'Independently verified forced-mate accuracy',
                     'Accuracy (%)', percent=True, category='mate')
    fig, ax = make_figure('Independently verified forced-mate accuracy\nAll tested configurations achieved identical results', 'Accuracy (%)')
    ax.plot([1, 2, 3], [values['B'][d] for d in (1, 2, 3)], marker='o',
            linewidth=2.5, label='A–E: all five configurations (depths 1–3)')
    ax.plot([3, 4, 5], [values['B'][d] for d in (3, 4, 5)], marker='s',
            markevery=[1, 2], linestyle='--', linewidth=2.5,
            label='B–E: Alpha-Beta variants (depths 4–5)')
    for d in range(1, 6):
        y = values['B'][d]
        ax.annotate(f'{y:g}%', (d, y), xytext=(0, -18 if y >= 95 else 9),
                    textcoords='offset points', ha='center', fontsize=10)
    ax.set_xticks(range(1, 6))
    ax.set_ylim(0, 110)
    ax.legend(fontsize=9, loc='lower right')
    return fig


def paired_line(rows, before, after, field, title, ylabel, baseline):
    fig, ax = make_figure(title, ylabel)
    selected = sorted((r for r in rows if (r['before_config'], r['after_config']) == (before, after)), key=lambda r: int(r['ai_depth']))
    if not selected:
        raise ValueError(f'No matched comparisons for {before} -> {after}')
    x = [int(r['ai_depth']) for r in selected]
    y = [number(r, field) for r in selected]
    ax.plot(x, y, marker='o', linewidth=2)
    ax.axhline(baseline, linestyle='--', color='0.5', linewidth=1)
    ax.set_xticks(x)
    if field.endswith('_pct'):
        ax.set_ylim(min(0, min(y) - 5), max(100, max(y) + 5))
    for xx, yy in zip(x, y):
        ax.annotate(f'{yy:.2f}' + ('%' if field.endswith('_pct') else 'x'), (xx, yy), xytext=(0, 8), textcoords='offset points', ha='center', fontsize=9)
    ax.margins(y=.2)
    return fig


def puzzle_categories(rows, depth=3):
    fig, ax = make_figure(f'Published puzzle first-move agreement at depth {depth}', 'Agreement (%)', 'Puzzle category')
    cats = ('tactical', 'endgame', 'mate')
    width = .15
    for i, (config, label) in enumerate(CONFIGS.items()):
        values = []
        for cat in cats:
            match = next((r for r in rows if r['config_id'] == config and r['category'] == cat and int(r['ai_depth']) == depth), None)
            values.append(number(match, 'puzzle_first_move_match_pct') if match else math.nan)
        ax.bar([j+(i-2)*width for j in range(len(cats))], values, width, label=f'{config}: {label}')
    ax.set_xticks(range(3), ['Tactical (8)', 'Endgame (8)', 'Forced mate (4)'])
    ax.set_ylim(0, 105)
    ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(.5, -.13), ncol=3)
    return fig


def node_breakdown(rows):
    fig, ax = make_figure('Configuration E: total nodes and quiescence subset', 'Mean nodes per position (log scale)')
    selected = sorted((r for r in rows if r['config_id'] == 'E' and r['category'] == 'all'), key=lambda r: int(r['ai_depth']))
    depths = [int(r['ai_depth']) for r in selected]
    totals = [number(r, 'mean_ai_nodes') for r in selected]
    qnodes = [number(r, 'mean_ai_qnodes') for r in selected]
    if any(q < 0 or q > t for q,t in zip(qnodes,totals)):
        raise ValueError('Quiescence nodes must be a subset of total nodes')
    ax.plot(depths, totals, marker='o', label='Total nodes (includes quiescence)')
    ax.plot(depths, [q if q > 0 else math.nan for q in qnodes], marker='s', linestyle='--', label='Quiescence nodes (subset)')
    ax.set_yscale('log')
    ax.set_xticks(depths)
    ax.legend(fontsize=9)
    return fig


def tradeoff(rows):
    fig, ax = make_figure('Search time vs. centipawn loss', 'Mean centipawn loss (cp; lower is better)', 'Mean of per-position median search times (ms, log scale)')
    for config, label in CONFIGS.items():
        selected = sorted((r for r in rows if r['config_id'] == config and r['category'] == 'all'), key=lambda r: int(r['ai_depth']))
        x = [number(r, 'mean_position_median_time_ms') for r in selected]
        y = [number(r, 'mean_cpl') for r in selected]
        ax.plot(x, y, marker='o', linewidth=1, alpha=.8, label=f'{config}: {label}')
        # Label deepest point only to limit overlapping annotations.
        if selected and math.isfinite(y[-1]):
            ax.annotate(f'{config}{selected[-1]["ai_depth"]}', (x[-1], y[-1]), xytext=(5, 4), textcoords='offset points', fontsize=8)
    ax.set_xscale('log')
    ax.legend(fontsize=8)
    return fig


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', type=Path, default=RESULTS / 'summary_results.csv')
    parser.add_argument('--comparisons', type=Path, default=RESULTS / 'comparison_results.csv')
    parser.add_argument('--output-dir', type=Path, default=RESULTS / 'figures')
    parser.add_argument('--formats', nargs='+', choices=('png', 'pdf'), default=['png', 'pdf'])
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args(argv)
    summary, comparisons = read_csv(args.summary), read_csv(args.comparisons)
    ref_depths = {r['stockfish_depth'] for r in summary}
    if len(ref_depths) != 1:
        raise ValueError('Expected one Stockfish reference depth')
    ref_depth = next(iter(ref_depths))
    specs = [
        ('01_search_nodes', lambda: lines(summary, 'mean_ai_nodes', 'Search nodes vs. depth', 'Mean total nodes (log scale)', log=True)),
        ('02_search_time', lambda: lines(summary, 'mean_position_median_time_ms', 'Search time vs. depth', 'Mean of per-position median times (ms, log scale)', log=True)),
        ('03_alpha_beta_node_reduction', lambda: paired_line(comparisons, 'A', 'B', 'main_node_reduction_pct', 'Alpha-Beta pruning vs. Minimax', 'Total node reduction (%)', 0)),
        ('04_move_ordering_speedup', lambda: paired_line(comparisons, 'B', 'C', 'speedup', 'Effect of move ordering on search speed', 'Speedup (unordered / ordered)', 1)),
        ('05_centipawn_loss', lambda: lines(summary, 'mean_cpl', 'Move quality vs. search depth\nNumerical CPL only; mate scores excluded', 'Mean centipawn loss (cp; lower is better)')),
        ('06_stockfish_agreement', lambda: lines(summary, 'stockfish_agreement_pct', f'Move agreement with Stockfish (depth {ref_depth})', 'Agreement (%)', percent=True)),
        ('07_puzzle_agreement', lambda: puzzle_categories(summary)),
        ('08_forced_mate_accuracy', lambda: forced_mate_accuracy(summary)),
        ('09_quiescence_nodes', lambda: node_breakdown(summary)),
        ('10_time_quality_tradeoff', lambda: tradeoff(summary)),
    ]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if not args.overwrite:
        for name, _ in specs:
            for extension in args.formats:
                path = args.output_dir / f'{name}.{extension}'
                if path.exists():
                    raise FileExistsError(f'{path} already exists. Use --overwrite to replace figures.')
    for name, build in specs:
        save(build(), args.output_dir, name, args.formats)
    print(f'Generated {len(specs)} figures in {args.output_dir}')


if __name__ == '__main__':
    main()
