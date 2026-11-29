import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 300,
    chess.BISHOP: 300,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}

CHECKMATE_SCORE = 100_000


def calculate_material(board: chess.Board, color: chess.Color) -> int:
    """Calculate the total material value for a given player."""
    total_material = 0

    for piece_type, value in PIECE_VALUES.items():
        pieces = board.pieces(piece_type, color)
        total_material += len(pieces) * value

    return total_material


def evaluate_board(board: chess.Board) -> int:
    """Evaluate a chess position from White's perspective."""
    outcome = board.outcome()

    # Handle terminal states
    if outcome is not None:
        if outcome.winner == chess.WHITE:
            return CHECKMATE_SCORE
        elif outcome.winner == chess.BLACK:
            return -CHECKMATE_SCORE

        return 0

    # Calculate material values
    white_material_value = calculate_material(board, chess.WHITE)
    black_material_value = calculate_material(board, chess.BLACK)

    return white_material_value - black_material_value