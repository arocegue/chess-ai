"""Quiescence search: don't stop searching in the middle of a capture sequence.

Without it, the search suffers from the "horizon effect": if the last move
searched is a capture, the recapture is past the depth limit and never seen.
Queen takes a defended pawn then looks like winning a pawn, when really the
queen is lost on the next move. The side that moves last in the search gets
"free" captures, so every position looks worse than it is for the other side.

So when minimax or alpha-beta reach their depth limit, they call quiescence()
instead of evaluating straight away. It keeps following captures (and queen
promotions) until the position is quiet, and only then evaluates.

Quiescence always uses alpha-beta pruning and move ordering, even under plain
minimax or with the main search's move ordering switched off. Without them it
searches every possible order of every capture sequence, which explodes: a
single depth-1 search of a middlegame position did not finish in 4 minutes
without pruning, and took 46s without ordering. Pruning and ordering never
change the score it returns, only how long it takes.

Cost: it makes the search slower (more positions) but much smarter. Under
alpha-beta, depth 4 takes roughly 0.1-2.5s per move instead of ~0.2s; plain
minimax becomes impractical past depth 2-3 in busy positions.
"""

import chess

from ai.evaluation import EvaluationFunction, is_search_draw, no_legal_moves_score, static_eval
from ai.move_ordering import order_moves


def tactical_moves(board: chess.Board) -> list[chess.Move]:
    """Captures and queen promotions: the moves that suddenly change the material.

    Quiescence search only follows these. Leaving out quiet moves is what
    keeps it small, and it always ends: every capture removes a piece and
    every promotion uses up a pawn.
    """
    moves = list(board.generate_legal_captures())  # includes en passant and capturing promotions

    # Promotions that don't capture anything (queen only; under-promotions are rarely useful).
    our_pawns = board.pawns & board.occupied_co[board.turn]
    last_rank = chess.BB_RANK_8 if board.turn == chess.WHITE else chess.BB_RANK_1
    for move in board.generate_legal_moves(our_pawns, last_rank & ~board.occupied):
        if move.promotion == chess.QUEEN:
            moves.append(move)

    return moves


def quiescence(
    board: chess.Board,
    alpha: float,
    beta: float,
    stats: dict,
    evaluate: EvaluationFunction = static_eval,
    draw_score: int = 0,
) -> int:
    """Score `board` by searching captures until the position is quiet.

    "Stand pat": the side to move is never forced to capture. It could make a
    quiet move instead, so the static evaluation is (roughly) the least it can
    get, and a capture is only worth taking if it does better than that.

    alpha/beta work as in alpha-beta search. Call with (-math.inf, math.inf)
    to get the exact score.
    """
    stats["nodes"] += 1
    stats["qnodes"] += 1  # positions visited by quiescence search

    if is_search_draw(board):
        return draw_score

    # Checkmate or stalemate? (any() stops at the first legal move it finds.)
    # This catches mates delivered by a capture, e.g. Rxd8#.
    if not any(board.generate_legal_moves()):
        return no_legal_moves_score(board, 0, draw_score)

    # Simplification: we stand pat even when in check, instead of searching
    # every way out of check. Searching all check escapes made quiescence
    # about 1.5x slower, and mates are still caught by the line above.
    best_score = evaluate(board)  # stand pat
    maximizing = board.turn == chess.WHITE

    # If standing pat is already better than the opponent would ever
    # allow, there is no need to look at captures.
    if maximizing:
        if best_score >= beta:
            return best_score
        alpha = max(alpha, best_score)
    else:
        if best_score <= alpha:
            return best_score
        beta = min(beta, best_score)

    # Best-looking captures first (MVV-LVA), so pruning cuts off as early as possible.
    moves = order_moves(board, tactical_moves(board))

    for move in moves:
        board.push(move)
        score = quiescence(board, alpha, beta, stats, evaluate, draw_score)
        board.pop()

        if maximizing:
            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
        else:
            best_score = min(best_score, score)
            beta = min(beta, best_score)
        if alpha >= beta:
            break

    return best_score
