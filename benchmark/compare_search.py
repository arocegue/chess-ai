"""Compare plain minimax with alpha-beta (with and without move ordering).

Run from the repo root:
    python -m benchmark.compare_search                    # depths 1-3
    python -m benchmark.compare_search 4                  # depths 1-4 (plain minimax gets slow)
    python -m benchmark.compare_search 2 --quiescence     # include quiescence search

For each position and depth it prints the move chosen, its score, how many
positions were searched and how long it took. All three searches should agree
on the score: pruning makes the search faster, not less accurate.

Quiescence search is off by default here, so the table compares the search
algorithms themselves. With it on, plain minimax becomes very slow (it has to
run a quiescence search at every one of its many leaf positions), so keep the
depth at 2 or below when using --quiescence.
"""

import argparse

import chess

from ai import alpha_beta, minimax

POSITIONS = {
    "Starting position": chess.STARTING_FEN,
    "Italian Game middlegame": "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
    "Tactical middlegame": "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
}


def main(max_depth: int, use_quiescence: bool) -> None:
    searches = {
        "minimax": lambda board, depth: minimax.find_best_move(
            board, depth, use_quiescence=use_quiescence),
        "alpha-beta": lambda board, depth: alpha_beta.find_best_move(
            board, depth, use_quiescence=use_quiescence, use_move_ordering=False),
        "alpha-beta + ordering": lambda board, depth: alpha_beta.find_best_move(
            board, depth, use_quiescence=use_quiescence),
    }

    print(f"Quiescence search: {'on' if use_quiescence else 'off'}")
    for name, fen in POSITIONS.items():
        board = chess.Board(fen)
        print(f"\n{name}  ({board.legal_moves.count()} legal moves)")
        print(f"  {'depth':>5}  {'search':<22} {'move':<7} {'score':>7} {'nodes':>11} {'time':>9}")

        for depth in range(1, max_depth + 1):
            scores = set()
            for search_name, search in searches.items():
                move, score, stats = search(board, depth)
                scores.add(score)
                print(
                    f"  {depth:>5}  {search_name:<22} {board.san(move):<7} {score:>7}"
                    f" {stats['nodes']:>11,} {stats['time']:>8.2f}s"
                )
            agreement = "all searches agree" if len(scores) == 1 else "SCORES DIFFER - bug!"
            print(f"  {'':>5}  ({agreement})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("max_depth", nargs="?", type=int, default=3, help="search depths 1..max_depth (default 3)")
    parser.add_argument("--quiescence", action="store_true", help="turn quiescence search on")
    args = parser.parse_args()
    main(args.max_depth, args.quiescence)
