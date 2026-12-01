"""Minimax search with a depth limit and quiescence search.

How the pieces fit together:
  * find_best_move() is what the rest of the app calls. It tries every legal
    move from the current position and returns the one with the best score.
  * minimax() scores a position by looking ahead: White picks the move with
    the highest score, Black picks the move with the lowest score.
  * The depth limit is the `depth` argument. Every move made lowers it by 1.
  * At the depth limit, quiescence search (quiescence.py) takes over: it
    keeps following captures until the position is quiet, then evaluates.
    This avoids the "horizon effect" (see quiescence.py).

Depth is counted in plies (half-moves): depth 2 = one move for each side.
All scores are from White's point of view (positive = good for White).

alpha_beta.py gives exactly the same scores while searching far fewer
positions; this file is kept as the simple baseline to compare against.
(The quiescence search at the leaves always uses pruning, in both files:
without it, capture sequences explode. See quiescence.py.)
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
from ai.quiescence import quiescence


def minimax(
    board: chess.Board,
    depth: int,
    stats: dict,
    evaluate: EvaluationFunction = static_eval,
    draw_score: int = 0,
    use_quiescence: bool = True,
) -> int:
    """Return the minimax score of `board`, searching `depth` plies ahead.

    draw_score: the score given to draws (repetition, stalemate, ...).
        find_best_move sets it so the AI slightly dislikes draws (see CONTEMPT).
    use_quiescence: False evaluates straight away at the depth limit
        (useful to demonstrate the horizon effect).

    `board` is changed while searching (push/pop) but is always restored to
    its original state before this function returns.
    """
    if depth == 0 and use_quiescence:
        # Depth limit reached: hand over to quiescence search, which keeps
        # following captures until the position is quiet, then evaluates.
        # The full (-inf, inf) window makes it return the exact score.
        return quiescence(board, -math.inf, math.inf, stats, evaluate, draw_score)

    stats["nodes"] += 1  # count every position we look at, for benchmarking

    # Draw by insufficient material or by repeating an earlier position:
    # nothing to search. (See is_search_draw in evaluation.py.)
    if is_search_draw(board):
        return draw_score

    if depth == 0:
        # Depth limit without quiescence: evaluate the position as it stands,
        # after making sure it isn't checkmate or stalemate. any() stops at
        # the first legal move, which is much cheaper than listing them all.
        if not any(board.generate_legal_moves()):
            return no_legal_moves_score(board, depth, draw_score)
        return evaluate(board)

    # Generating the moves also tells us if the game is over: no legal moves
    # means checkmate or stalemate, found here at any depth.
    moves = list(board.legal_moves)
    if not moves:
        return no_legal_moves_score(board, depth, draw_score)

    if board.turn == chess.WHITE:
        # White is the maximizing player.
        best_score = -math.inf
        for move in moves:
            board.push(move)
            score = minimax(board, depth - 1, stats, evaluate, draw_score, use_quiescence)
            board.pop()  # undo the move so the next one starts from the same position
            best_score = max(best_score, score)
        return best_score

    # Black is the minimizing player.
    best_score = math.inf
    for move in moves:
        board.push(move)
        score = minimax(board, depth - 1, stats, evaluate, draw_score, use_quiescence)
        board.pop()
        best_score = min(best_score, score)
    return best_score


def find_best_move(
    board: chess.Board,
    depth: int,
    evaluate: EvaluationFunction = static_eval,
    contempt: int = CONTEMPT,
    use_quiescence: bool = True,
) -> tuple[chess.Move | None, int, dict]:
    """Pick the best move for the side to move.

    Args:
        board: the current position. It is copied (including the move
            history, which is needed to spot repetitions), so the real game
            is never changed.
        depth: how many plies to look ahead (must be at least 1).
        evaluate: the evaluation function to use at the depth limit. Pass
            ai.evaluation.static_material to compare against the basic version.
        contempt: how much the AI dislikes draws (see CONTEMPT). 0 = neutral.
        use_quiescence: set False to switch off quiescence search.

    Returns:
        (best_move, score, stats)
        best_move is None if the game is already over.
        stats = {"nodes": all positions searched,
                 "qnodes": how many of those were quiescence search,
                 "time": seconds taken, "depth": depth}

    alpha_beta.find_best_move has the same signature, so the app and the
    benchmark can swap between the two algorithms.
    """
    if depth < 1:
        raise ValueError("depth must be at least 1")

    board = board.copy()
    stats = {"nodes": 0, "qnodes": 0, "time": 0.0, "depth": depth}
    start = time.perf_counter()

    if board.is_game_over():
        stats["time"] = time.perf_counter() - start
        return None, terminal_score(board), stats

    maximizing = board.turn == chess.WHITE
    draw_score = draw_score_for(board.turn, contempt)  # draws are slightly bad for us
    best_move = None
    best_score = -math.inf if maximizing else math.inf

    for move in list(board.legal_moves):
        board.push(move)
        score = minimax(board, depth - 1, stats, evaluate, draw_score, use_quiescence)
        board.pop()

        # Strict comparison: when moves tie, the first one found is kept,
        # so the result is the same every time (makes testing easier).
        if (maximizing and score > best_score) or (not maximizing and score < best_score):
            best_move, best_score = move, score

    stats["time"] = time.perf_counter() - start
    return best_move, best_score, stats


if __name__ == "__main__":
    # Quick manual check from the repo root:
    #   python -m ai.minimax 3
    #   python -m ai.minimax 2 "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
    search_depth = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    fen = sys.argv[2] if len(sys.argv) > 2 else chess.STARTING_FEN

    position = chess.Board(fen)
    move, score, info = find_best_move(position, search_depth)
    print(position)
    print()
    print(f"Best move: {position.san(move) if move else None} ({move})")
    print(f"Score:     {score}")
    print(f"Nodes:     {info['nodes']:,} ({info['qnodes']:,} in quiescence search)")
    print(f"Time:      {info['time']:.2f}s")
