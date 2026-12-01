"""Move ordering: decide which moves to search first.

Alpha-beta pruning cuts off the most when the best move is tried first,
so moves that are likely to be good (captures, promotions) go to the front.
Used by alpha-beta search and by quiescence search.
"""

import chess

# Rough piece values used only to sort moves. The king counts as the most
# valuable attacker, so a capture made by the king is tried after other
# captures of the same piece.
ORDER_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 10,
}


def move_order_score(board: chess.Board, move: chess.Move) -> int:
    """How promising a move looks before searching it (higher = try earlier).

    Captures use MVV-LVA, "Most Valuable Victim, Least Valuable Attacker":
    capturing a big piece with a small one (pawn takes queen) comes first,
    capturing a small piece with a big one (queen takes pawn) comes later.
    Promotions also come early. Quiet moves score 0.
    """
    score = 0

    if board.is_capture(move):
        if board.is_en_passant(move):
            victim = chess.PAWN  # the captured pawn is not on the destination square
        else:
            victim = board.piece_type_at(move.to_square)
        attacker = board.piece_type_at(move.from_square)
        score += 100 + 10 * ORDER_VALUES[victim] - ORDER_VALUES[attacker]

    if move.promotion:
        score += 100 + 10 * ORDER_VALUES[move.promotion]

    return score


def order_moves(board: chess.Board, moves: list[chess.Move]) -> list[chess.Move]:
    """Return the moves sorted best-looking first.

    Python's sort is stable, so moves with equal scores (e.g. all quiet moves)
    keep their original order and the search stays deterministic.
    """
    return sorted(moves, key=lambda move: move_order_score(board, move), reverse=True)
