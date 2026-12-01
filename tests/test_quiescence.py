import math

import chess
import pytest

from ai import alpha_beta, minimax
from ai.evaluation import CHECKMATE_SCORE, CONTEMPT, static_eval
from ai.quiescence import quiescence, tactical_moves

SEARCHES = [minimax.find_best_move, alpha_beta.find_best_move]


def new_stats():
    return {"nodes": 0, "qnodes": 0}


# --- Which moves quiescence follows -------------------------------------------

def test_tactical_moves_are_captures_and_queen_promotions():
    # White can capture on d5 (pawn or queen) and promote on a8; everything else is quiet.
    board = chess.Board("4k3/P7/8/3p4/4P3/8/8/3QK3 w - - 0 1")
    moves = {move.uci() for move in tactical_moves(board)}
    assert moves == {"e4d5", "d1d5", "a7a8q"}


def test_tactical_moves_include_en_passant():
    board = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    assert chess.Move.from_uci("e5d6") in tactical_moves(board)


def test_quiet_position_scores_its_static_evaluation():
    board = chess.Board()  # no captures available
    assert quiescence(board, -math.inf, math.inf, new_stats()) == static_eval(board)


def test_detects_checkmate_and_stalemate():
    mated = chess.Board("R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1")
    assert quiescence(mated, -math.inf, math.inf, new_stats()) == CHECKMATE_SCORE

    stalemate = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert quiescence(stalemate, -math.inf, math.inf, new_stats(), draw_score=-20) == -20


def test_follows_a_capture_sequence():
    # Black to move. Standing pat, White looks a queen up, but ...cxd5 wins it back:
    # quiescence must see that the position is roughly level.
    board = chess.Board("4k3/8/2p5/3Q4/8/8/8/4K3 b - - 0 1")
    assert static_eval(board) > 800
    assert abs(quiescence(board, -math.inf, math.inf, new_stats())) < 200


# --- Effect on the search -------------------------------------------------------

@pytest.mark.parametrize("search", SEARCHES)
def test_fixes_horizon_effect_at_depth_one(search):
    # Qxd5 grabs a pawn but loses the queen to cxd5.
    fen = "4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1"
    move_without, _, _ = search(chess.Board(fen), 1, use_quiescence=False)
    move_with, _, _ = search(chess.Board(fen), 1)
    assert move_without.uci() == "d1d5"
    assert move_with.uci() != "d1d5"


def test_opening_position_no_longer_looks_lost():
    # The rook-shuffling position: without quiescence every White move scores
    # -60 or worse at depth 4 (the opponent grabs a pawn on the last ply), so
    # repeating moves for a draw looked best. With quiescence it's about level.
    board = chess.Board()
    for san in ["Nf3", "Nc6", "Nc3", "Nf6", "Rg1", "Rg8"]:
        board.push_san(san)

    _, score_without, _ = alpha_beta.find_best_move(board, 4, use_quiescence=False)
    move, score_with, _ = alpha_beta.find_best_move(board, 4)
    assert score_without <= -60
    assert score_with > -CONTEMPT  # better than taking a draw
    assert board.san(move) != "Rh1"


def test_self_play_at_depth_4_does_not_repeat():
    # Before quiescence this game was repeating rook moves by move 5.
    board = chess.Board()
    for _ in range(16):
        move, _, _ = alpha_beta.find_best_move(board, 4)
        board.push(move)
        assert not board.can_claim_threefold_repetition()
