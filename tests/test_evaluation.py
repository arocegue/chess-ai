import chess
import pytest

from ai.evaluation import (
    CHECKMATE_SCORE,
    KING_ENDGAME_TABLE,
    KING_MIDDLEGAME_TABLE,
    PIECE_SQUARE_TABLES,
    PIECE_VALUES,
    evaluate_board,
    evaluate_material,
    is_endgame,
    no_legal_moves_score,
    static_eval,
    static_material,
    table_index,
)

WHITE_MATED_BLACK = "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
BLACK_MATED_WHITE = "8/8/8/8/8/6k1/6q1/7K w - - 0 1"
STALEMATE = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
INSUFFICIENT_MATERIAL = "4k3/8/8/8/8/8/8/4K3 w - - 0 1"

BOTH_EVALUATIONS = [evaluate_material, evaluate_board]


# --- Shared behaviour (both versions) ---------------------------------------

@pytest.mark.parametrize("evaluate", BOTH_EVALUATIONS)
def test_starting_position_is_equal(evaluate):
    assert evaluate(chess.Board()) == 0


@pytest.mark.parametrize("evaluate", BOTH_EVALUATIONS)
def test_white_wins_by_checkmate(evaluate):
    assert evaluate(chess.Board(WHITE_MATED_BLACK)) == CHECKMATE_SCORE


@pytest.mark.parametrize("evaluate", BOTH_EVALUATIONS)
def test_black_wins_by_checkmate(evaluate):
    assert evaluate(chess.Board(BLACK_MATED_WHITE)) == -CHECKMATE_SCORE


@pytest.mark.parametrize("evaluate", BOTH_EVALUATIONS)
@pytest.mark.parametrize("fen", [STALEMATE, INSUFFICIENT_MATERIAL])
def test_draws_score_zero(evaluate, fen):
    assert evaluate(chess.Board(fen)) == 0


@pytest.mark.parametrize("evaluate", BOTH_EVALUATIONS)
def test_extra_queen_is_good_for_white(evaluate):
    board = chess.Board()
    board.remove_piece_at(chess.D8)
    assert evaluate(board) > 800


# --- Basic (material only) --------------------------------------------------

def test_material_values_are_exact():
    board = chess.Board()
    board.remove_piece_at(chess.D8)  # Black loses the queen
    assert evaluate_material(board) == 900

    board = chess.Board()
    board.remove_piece_at(chess.B1)  # White loses a knight
    assert evaluate_material(board) == -300


# --- Enhanced (material + piece-square tables) ------------------------------

@pytest.mark.parametrize("fen", [
    chess.STARTING_FEN,
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
    "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
    "8/5k2/8/3K4/8/2P5/8/8 w - - 0 1",
    "4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1",
])
def test_mirrored_position_gives_opposite_score(fen):
    # Swapping colours and flipping the board must negate the score. This catches
    # mistakes in how the tables are looked up for White vs Black.
    board = chess.Board(fen)
    assert evaluate_board(board.mirror()) == -evaluate_board(board)


# Note: the positions below include a pawn so they are not automatic draws
# (king + knight vs king is insufficient material and always scores 0).

def test_central_knight_beats_corner_knight():
    centre = chess.Board("4k3/7p/8/8/4N3/8/8/4K3 w - - 0 1")
    corner = chess.Board("4k3/7p/8/8/8/8/8/N3K3 w - - 0 1")
    assert evaluate_board(centre) > evaluate_board(corner)


def test_advanced_pawn_beats_home_pawn():
    advanced = chess.Board("4k3/8/4P3/8/8/8/8/4K3 w - - 0 1")
    home = chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")
    assert evaluate_board(advanced) > evaluate_board(home)


def test_endgame_detection():
    assert not is_endgame(chess.Board())
    assert is_endgame(chess.Board("4k3/pppp4/8/8/8/8/PPPP4/4K3 w - - 0 1"))       # no queens
    assert is_endgame(chess.Board("3qk3/pp6/8/8/8/8/PP6/2NQK3 w - - 0 1"))        # queen + one minor
    assert not is_endgame(chess.Board("3qk3/pp6/8/8/8/8/PP6/R2QK3 w - - 0 1"))    # queen + rook


def test_king_wants_the_centre_in_the_endgame():
    centre = chess.Board("4k3/7p/8/8/3K4/8/P7/8 w - - 0 1")
    corner = chess.Board("4k3/7p/8/8/8/8/P7/K7 w - - 0 1")
    assert evaluate_board(centre) > evaluate_board(corner)


# --- Fast evaluation used by the search -------------------------------------

NON_TERMINAL_POSITIONS = [
    chess.STARTING_FEN,
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
    "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "8/5k2/8/3K4/8/2P5/8/8 w - - 0 1",
    "4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1",
]


def slow_reference_eval(board: chess.Board) -> int:
    """Straightforward version of static_eval, written directly from the tables.

    static_eval uses precomputed lookups for speed; this checks they hold the
    same numbers as the readable tables in evaluation.py.
    """
    endgame = is_endgame(board)
    total = 0
    for square, piece in board.piece_map().items():
        sign = 1 if piece.color == chess.WHITE else -1
        index = table_index(square, piece.color)
        if piece.piece_type == chess.KING:
            king_table = KING_ENDGAME_TABLE if endgame else KING_MIDDLEGAME_TABLE
            total += sign * king_table[index]
        else:
            total += sign * (PIECE_VALUES[piece.piece_type] + PIECE_SQUARE_TABLES[piece.piece_type][index])
    return total


@pytest.mark.parametrize("fen", NON_TERMINAL_POSITIONS)
def test_static_eval_matches_reference(fen):
    board = chess.Board(fen)
    assert static_eval(board) == slow_reference_eval(board)


@pytest.mark.parametrize("fen", NON_TERMINAL_POSITIONS)
def test_static_versions_match_safe_versions_when_game_not_over(fen):
    board = chess.Board(fen)
    assert static_eval(board) == evaluate_board(board)
    assert static_material(board) == evaluate_material(board)


def test_static_eval_hand_computed():
    # White knight on e4: 300 + 20 (centre bonus). No queens -> endgame king table:
    # both kings on their home squares get -30 each, which cancels out.
    assert static_eval(chess.Board("4k3/8/8/8/4N3/8/8/4K3 w - - 0 1")) == 320


def test_no_legal_moves_score():
    assert no_legal_moves_score(chess.Board(WHITE_MATED_BLACK)) == CHECKMATE_SCORE
    assert no_legal_moves_score(chess.Board(BLACK_MATED_WHITE)) == -CHECKMATE_SCORE
    assert no_legal_moves_score(chess.Board(STALEMATE)) == 0
    assert no_legal_moves_score(chess.Board(STALEMATE), draw_score=-20) == -20  # contempt
    # Mates found with more search depth left (i.e. sooner) score higher.
    assert no_legal_moves_score(chess.Board(WHITE_MATED_BLACK), 2) == CHECKMATE_SCORE + 2
    assert no_legal_moves_score(chess.Board(BLACK_MATED_WHITE), 2) == -CHECKMATE_SCORE - 2
