import chess
import pytest

from ai.evaluation import CHECKMATE_SCORE, static_material
from ai.minimax import find_best_move


def best_uci(fen: str, depth: int, **kwargs) -> str:
    move, _, _ = find_best_move(chess.Board(fen), depth, **kwargs)
    return move.uci()


# --- Checkmates -------------------------------------------------------------

@pytest.mark.parametrize("depth", [1, 2, 3])
def test_white_finds_mate_in_one(depth):
    # Back-rank mate: Ra8#
    assert best_uci("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1", depth) == "a1a8"


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_black_finds_mate_in_one(depth):
    # Same position with colours swapped: Black (the minimizing side) plays Ra1#
    assert best_uci("r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1", depth) == "a8a1"


def test_prefers_the_fastest_mate():
    # At depth 3 the search can also see slower mates; it should still mate now.
    board = chess.Board("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
    move, score, _ = find_best_move(board, 3)
    board.push(move)
    assert board.is_checkmate()
    assert score > CHECKMATE_SCORE


def test_black_mate_gets_a_negative_score():
    # Scores are from White's point of view, so Black mating is a big negative number.
    _, score, _ = find_best_move(chess.Board("r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1"), 2)
    assert score < -CHECKMATE_SCORE


MATE_IN_TWO = "2r3k1/5ppp/8/8/8/8/3R1PPP/3R2K1 w - - 0 1"


def test_depth_three_finds_mate_in_two():
    # 1. Rd8+ Rxd8 2. Rxd8#  (3 plies: White, Black, White)
    move, score, _ = find_best_move(chess.Board(MATE_IN_TWO), 3)
    assert move.uci() == "d2d8"
    assert score >= CHECKMATE_SCORE


def test_depth_two_without_quiescence_cannot_see_mate_in_two():
    # The mate is 3 plies away, past the depth limit.
    _, score, _ = find_best_move(chess.Board(MATE_IN_TWO), 2, use_quiescence=False)
    assert score < CHECKMATE_SCORE


def test_quiescence_sees_mate_by_capture_at_depth_two():
    # The final move, 2. Rxd8#, is a capture, so quiescence search follows it.
    _, score, _ = find_best_move(chess.Board(MATE_IN_TWO), 2)
    assert score >= CHECKMATE_SCORE


# --- Material ---------------------------------------------------------------

def test_white_captures_free_rook():
    assert best_uci("4k3/8/8/8/3r4/8/8/3QK3 w - - 0 1", 1) == "d1d4"


def test_black_captures_free_rook():
    assert best_uci("3qk3/8/8/3R4/8/8/8/4K3 b - - 0 1", 1) == "d8d5"


DEFENDED_PAWN = "4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1"


def test_horizon_effect_without_quiescence():
    # Qxd5 wins a pawn, but cxd5 then wins the queen.
    # Without quiescence, depth 1 cannot see the recapture (the "horizon effect")
    # and grabs the pawn; depth 2 sees one move further and avoids it.
    assert best_uci(DEFENDED_PAWN, 1, use_quiescence=False) == "d1d5"
    assert best_uci(DEFENDED_PAWN, 2, use_quiescence=False) != "d1d5"


def test_quiescence_fixes_the_horizon_effect():
    # Quiescence follows the recapture cxd5, so even depth 1 avoids Qxd5.
    assert best_uci(DEFENDED_PAWN, 1) != "d1d5"


# --- Evaluation choice ------------------------------------------------------

def test_material_only_evaluation_is_aimless_in_the_opening():
    # With material only, every opening move scores 0, so the first legal move wins.
    assert best_uci(chess.STARTING_FEN, 2, evaluate=static_material) == "g1h3"


def test_enhanced_evaluation_develops_in_the_opening():
    move = best_uci(chess.STARTING_FEN, 2)
    assert move not in {"g1h3", "b1a3", "a2a3", "h2h3"}


# --- Search mechanics -------------------------------------------------------

def test_does_not_modify_the_input_board():
    board = chess.Board()
    board.push_uci("e2e4")
    fen_before = board.fen()
    stack_before = list(board.move_stack)

    find_best_move(board, 2)

    assert board.fen() == fen_before
    assert board.move_stack == stack_before


def test_returns_none_when_game_is_over():
    # Black is already checkmated.
    move, score, _ = find_best_move(chess.Board("R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1"), 2)
    assert move is None
    assert score == CHECKMATE_SCORE


def test_counts_nodes_without_quiescence():
    board = chess.Board()
    _, _, stats1 = find_best_move(board, 1, use_quiescence=False)
    _, _, stats2 = find_best_move(board, 2, use_quiescence=False)
    assert stats1["nodes"] == 20  # 20 legal moves from the starting position
    assert stats2["nodes"] == 20 + 20 * 20
    assert stats2["qnodes"] == 0
    assert stats2["depth"] == 2
    assert stats2["time"] >= 0


def test_counts_quiescence_nodes():
    _, _, stats = find_best_move(chess.Board(), 2)
    # 20 positions after White's move are searched normally; the 400 positions
    # at the depth limit go to quiescence, plus any captures it follows
    # (e.g. after 1.e4 d5, White can play exd5).
    assert stats["nodes"] - stats["qnodes"] == 20
    assert stats["qnodes"] > 400


def test_rejects_depth_zero():
    with pytest.raises(ValueError):
        find_best_move(chess.Board(), 0)
