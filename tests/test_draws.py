"""Draw handling in the search: repetition, insufficient material, contempt."""

import math

import chess
import pytest

from ai import alpha_beta, minimax
from ai.evaluation import CONTEMPT, draw_score_for, is_search_draw

SEARCHES = [minimax.find_best_move, alpha_beta.find_best_move]

# White is a queen up. The kings can walk f1/f8 and back to repeat this position.
QUEEN_UP = "4k3/8/8/8/8/8/8/3QK3 w - - 0 1"


def play(fen: str, moves: list[str]) -> chess.Board:
    board = chess.Board(fen)
    for uci in moves:
        board.push_uci(uci)
    return board


# --- Detecting draws -----------------------------------------------------------

def test_repeated_position_is_a_draw():
    repeated = play(QUEEN_UP, ["e1f1", "e8f8", "f1e1", "f8e8"])  # back where we started
    assert is_search_draw(repeated)
    assert not is_search_draw(chess.Board(QUEEN_UP))


def test_insufficient_material_is_a_draw():
    assert is_search_draw(chess.Board("4k3/8/8/8/8/8/8/4K3 w - - 0 1"))


def test_repetition_scores_as_a_draw_inside_the_search():
    repeated = play(QUEEN_UP, ["e1f1", "e8f8", "f1e1", "f8e8"])
    assert minimax.minimax(repeated, 2, {"nodes": 0, "qnodes": 0}) == 0
    assert alpha_beta.alphabeta(repeated, 2, -math.inf, math.inf, {"nodes": 0, "qnodes": 0, "cutoffs": 0}) == 0

    # The same position reached without repeating is simply a queen up.
    assert minimax.minimax(chess.Board(QUEEN_UP), 2, {"nodes": 0, "qnodes": 0}) > 800


# --- How the AI uses repetition -------------------------------------------------

@pytest.mark.parametrize("search", SEARCHES)
def test_losing_side_goes_for_the_repetition(search):
    board = play(QUEEN_UP, ["e1f1", "e8f8", "f1e1"])  # Black to move, a queen down
    move, score, _ = search(board, 2)
    assert move.uci() == "f8e8"  # repeats the starting position
    # A draw: slightly bad for Black because of contempt, but far better than -900.
    assert score == CONTEMPT


@pytest.mark.parametrize("search", SEARCHES)
def test_winning_side_avoids_the_repetition(search):
    board = play(QUEEN_UP, ["e1f1", "e8f8"])  # White to move, a queen up
    move, score, _ = search(board, 2)
    # Kf1-e1 would let Black repeat the starting position on the next move.
    assert move.uci() != "f1e1"
    assert score > 800


def test_self_play_does_not_repeat_at_depth_3():
    board = chess.Board()
    for _ in range(40):
        move, _, _ = alpha_beta.find_best_move(board, 3)
        board.push(move)
        assert not board.can_claim_threefold_repetition()


# --- Contempt -----------------------------------------------------------------

def test_draw_score_is_slightly_bad_for_the_ai():
    assert draw_score_for(chess.WHITE) == -CONTEMPT
    assert draw_score_for(chess.BLACK) == CONTEMPT
    assert draw_score_for(chess.WHITE, contempt=0) == 0


@pytest.mark.parametrize("search", SEARCHES)
def test_contempt_zero_scores_draws_as_exactly_zero(search):
    board = play(QUEEN_UP, ["e1f1", "e8f8", "f1e1"])
    move, score, _ = search(board, 2, contempt=0)
    assert move.uci() == "f8e8"
    assert score == 0
