"""Minimax with alpha-beta pruning, move ordering and quiescence search.

Alpha-beta returns exactly the same score as plain minimax (minimax.py),
but skips parts of the game tree that cannot change the result.

While searching, it keeps track of two numbers:
  * alpha: the best score White is already guaranteed somewhere else in the tree.
  * beta:  the best score Black is already guaranteed somewhere else in the tree.

If a line ever becomes worse for one side than an option they already have
(alpha >= beta), that side would simply never let the game go down this line,
so the rest of its moves do not need to be searched. That skip is a "cutoff".

Move ordering (move_ordering.py) makes this far more effective: alpha-beta
cuts off the most when it happens to try the best move first.

At the depth limit, quiescence search (quiescence.py) keeps following
captures until the position is quiet, to avoid the horizon effect.

Depth is in plies; scores are from White's point of view, as in minimax.py.
"""

import math
import sys
import time

import chess

from ai.evaluation import (
    CONTEMPT,
    EvaluationFunction,
    draw_score_for,
    is_search_draw,
    no_legal_moves_score,
    static_eval,
    terminal_score,
)
from ai.move_ordering import ORDER_VALUES, move_order_score, order_moves  # noqa: F401 (re-exported)
from ai.quiescence import quiescence


def alphabeta(
    board: chess.Board,
    depth: int,
    alpha: float,
    beta: float,
    stats: dict,
    evaluate: EvaluationFunction = static_eval,
    use_move_ordering: bool = True,
    draw_score: int = 0,
    use_quiescence: bool = True,
) -> int:
    """Return the score of `board`, searching `depth` plies ahead with pruning.

    draw_score, use_quiescence: as in minimax.minimax.

    `board` is changed while searching (push/pop) but is always restored.
    """
    if depth == 0 and use_quiescence:
        # Depth limit reached: follow captures until the position is quiet.
        # (Quiescence always orders its captures, whatever use_move_ordering says.)
        return quiescence(board, alpha, beta, stats, evaluate, draw_score)

    stats["nodes"] += 1

    # Draw by insufficient material or by repeating an earlier position:
    # nothing to search. (See is_search_draw in evaluation.py.)
    if is_search_draw(board):
        return draw_score

    # Depth limit without quiescence: check for checkmate/stalemate, then evaluate.
    if depth == 0:
        if not any(board.generate_legal_moves()):
            return no_legal_moves_score(board, depth, draw_score)
        return evaluate(board)

    moves = list(board.legal_moves)
    if not moves:
        return no_legal_moves_score(board, depth, draw_score)

    if use_move_ordering:
        moves = order_moves(board, moves)

    if board.turn == chess.WHITE:
        # White is the maximizing player.
        best_score = -math.inf
        for move in moves:
            board.push(move)
            score = alphabeta(board, depth - 1, alpha, beta, stats, evaluate,
                              use_move_ordering, draw_score, use_quiescence)
            board.pop()

            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
            if alpha >= beta:
                # Black already has a better option elsewhere, so Black will
                # never allow this position. The remaining moves can't matter.
                stats["cutoffs"] += 1
                break
        return best_score

    # Black is the minimizing player.
    best_score = math.inf
    for move in moves:
        board.push(move)
        score = alphabeta(board, depth - 1, alpha, beta, stats, evaluate,
                          use_move_ordering, draw_score, use_quiescence)
        board.pop()

        best_score = min(best_score, score)
        beta = min(beta, best_score)
        if alpha >= beta:
            # White already has a better option elsewhere: prune.
            stats["cutoffs"] += 1
            break
    return best_score


def find_best_move(
    board: chess.Board,
    depth: int,
    evaluate: EvaluationFunction = static_eval,
    contempt: int = CONTEMPT,
    use_quiescence: bool = True,
    use_move_ordering: bool = True,
) -> tuple[chess.Move | None, int, dict]:
    """Pick the best move for the side to move, using alpha-beta pruning.

    Same arguments and return value as minimax.find_best_move, plus:
        use_move_ordering: set False to measure how much ordering helps the
            main search. (Quiescence search always orders its captures.)

    stats also includes "cutoffs": how many times the main search pruned a branch.
    """
    if depth < 1:
        raise ValueError("depth must be at least 1")

    board = board.copy()
    stats = {"nodes": 0, "qnodes": 0, "cutoffs": 0, "time": 0.0, "depth": depth}
    start = time.perf_counter()

    if board.is_game_over():
        stats["time"] = time.perf_counter() - start
        return None, terminal_score(board), stats

    moves = list(board.legal_moves)
    if use_move_ordering:
        moves = order_moves(board, moves)

    maximizing = board.turn == chess.WHITE
    draw_score = draw_score_for(board.turn, contempt)  # draws are slightly bad for us
    best_move = None
    best_score = -math.inf if maximizing else math.inf
    alpha, beta = -math.inf, math.inf

    for move in moves:
        board.push(move)
        score = alphabeta(board, depth - 1, alpha, beta, stats, evaluate,
                          use_move_ordering, draw_score, use_quiescence)
        board.pop()

        if (maximizing and score > best_score) or (not maximizing and score < best_score):
            best_move, best_score = move, score

        # The best score so far becomes the bar every later move has to beat.
        if maximizing:
            alpha = max(alpha, best_score)
        else:
            beta = min(beta, best_score)

    stats["time"] = time.perf_counter() - start
    return best_move, best_score, stats


if __name__ == "__main__":
    # Quick manual check from the repo root:
    #   python -m ai.alpha_beta 4
    #   python -m ai.alpha_beta 3 "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
    search_depth = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    fen = sys.argv[2] if len(sys.argv) > 2 else chess.STARTING_FEN

    position = chess.Board(fen)
    move, score, info = find_best_move(position, search_depth)
    print(position)
    print()
    print(f"Best move: {position.san(move) if move else None} ({move})")
    print(f"Score:     {score}")
    print(f"Nodes:     {info['nodes']:,} ({info['qnodes']:,} in quiescence search)")
    print(f"Cutoffs:   {info['cutoffs']:,}")
    print(f"Time:      {info['time']:.2f}s")
