import chess
import pytest

from ai import alpha_beta, minimax
from ai.alpha_beta import find_best_move, move_order_score, order_moves
from ai.evaluation import CHECKMATE_SCORE, draw_score_for

POSITIONS = [
    chess.STARTING_FEN,
    "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1",
    "2r3k1/5ppp/8/8/8/8/3R1PPP/3R2K1 w - - 0 1",       # mate in 2 for White
    "r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1",             # mate in 1 for Black
    "8/5k2/8/3K4/8/2P5/8/8 w - - 0 1",                  # pawn endgame
]


TACTICAL = POSITIONS[2]


def best_uci(fen: str, depth: int, **kwargs) -> str:
    move, _, _ = find_best_move(chess.Board(fen), depth, **kwargs)
    return move.uci()


# --- Alpha-beta must give the same answer as minimax --------------------------

def check_same_score(fen, depth, use_move_ordering, use_quiescence):
    board = chess.Board(fen)
    _, expected, _ = minimax.find_best_move(board, depth, use_quiescence=use_quiescence)
    move, score, _ = find_best_move(board, depth, use_quiescence=use_quiescence,
                                    use_move_ordering=use_move_ordering)
    assert score == expected

    # When several moves tie, alpha-beta may pick a different one than minimax,
    # so also check that the move it picked really achieves that score.
    if depth > 1:
        draw_score = draw_score_for(board.turn)
        board.push(move)
        stats = {"nodes": 0, "qnodes": 0}
        assert minimax.minimax(board, depth - 1, stats, draw_score=draw_score,
                               use_quiescence=use_quiescence) == expected


@pytest.mark.parametrize("use_move_ordering", [False, True])
@pytest.mark.parametrize("depth", [1, 2, 3])
@pytest.mark.parametrize("fen", POSITIONS)
def test_same_score_as_minimax_without_quiescence(fen, depth, use_move_ordering):
    check_same_score(fen, depth, use_move_ordering, use_quiescence=False)


# With quiescence, plain minimax gets very slow in busy positions, so the
# tactical middlegame is only checked at depth 1.
QUIESCENCE_CASES = [(fen, depth) for fen in POSITIONS for depth in (1, 2)
                    if not (fen == TACTICAL and depth == 2)]


@pytest.mark.parametrize("use_move_ordering", [False, True])
@pytest.mark.parametrize("fen,depth", QUIESCENCE_CASES)
def test_same_score_as_minimax_with_quiescence(fen, depth, use_move_ordering):
    check_same_score(fen, depth, use_move_ordering, use_quiescence=True)


@pytest.mark.parametrize("fen", POSITIONS[:3])
def test_searches_fewer_positions_than_minimax(fen):
    board = chess.Board(fen)
    _, _, plain = minimax.find_best_move(board, 3, use_quiescence=False)
    _, _, unordered = find_best_move(board, 3, use_quiescence=False, use_move_ordering=False)
    _, _, ordered = find_best_move(board, 3, use_quiescence=False)
    assert unordered["nodes"] < plain["nodes"]
    assert ordered["nodes"] <= unordered["nodes"]
    assert ordered["cutoffs"] > 0


@pytest.mark.parametrize("fen", POSITIONS[:2])
def test_searches_fewer_positions_than_minimax_with_quiescence(fen):
    board = chess.Board(fen)
    _, _, plain = minimax.find_best_move(board, 2)
    _, _, ordered = find_best_move(board, 2)
    assert ordered["nodes"] < plain["nodes"]


# --- Playing strength (same expectations as minimax) -------------------------

@pytest.mark.parametrize("depth", [1, 2, 3, 4])
def test_finds_mate_in_one(depth):
    assert best_uci("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1", depth) == "a1a8"
    assert best_uci("r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1", depth) == "a8a1"


def test_depth_three_finds_mate_in_two():
    move, score, _ = find_best_move(chess.Board("2r3k1/5ppp/8/8/8/8/3R1PPP/3R2K1 w - - 0 1"), 3)
    assert move.uci() == "d2d8"
    assert score >= CHECKMATE_SCORE


def test_captures_free_pieces():
    assert best_uci("4k3/8/8/8/3r4/8/8/3QK3 w - - 0 1", 2) == "d1d4"
    assert best_uci("3qk3/8/8/3R4/8/8/8/4K3 b - - 0 1", 2) == "d8d5"


def test_depth_two_avoids_defended_pawn():
    assert best_uci("4k3/8/2p5/3p4/8/8/8/3QK3 w - - 0 1", 2) != "d1d5"


def test_develops_in_the_opening():
    assert best_uci(chess.STARTING_FEN, 4) not in {"g1h3", "b1a3", "a2a3", "h2h3"}


# --- Move ordering ------------------------------------------------------------

def test_pawn_takes_queen_ordered_before_queen_takes_pawn():
    # White can play exd5 (pawn takes queen) or Qxa7 (queen takes pawn).
    board = chess.Board("4k3/p7/8/3q4/4P3/8/8/Q3K3 w - - 0 1")
    pawn_takes_queen = chess.Move.from_uci("e4d5")
    queen_takes_pawn = chess.Move.from_uci("a1a7")
    assert move_order_score(board, pawn_takes_queen) > move_order_score(board, queen_takes_pawn)

    ordered = order_moves(board, list(board.legal_moves))
    assert ordered[0] == pawn_takes_queen
    assert ordered.index(queen_takes_pawn) < ordered.index(chess.Move.from_uci("e1e2"))  # captures before quiet moves


def test_promotion_ordered_early():
    board = chess.Board("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    ordered = order_moves(board, list(board.legal_moves))
    assert ordered[0] == chess.Move.from_uci("a7a8q")


def test_en_passant_counts_as_capturing_a_pawn():
    board = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    en_passant = chess.Move.from_uci("e5d6")
    assert board.is_en_passant(en_passant)
    assert move_order_score(board, en_passant) > 0


# --- Search mechanics ---------------------------------------------------------

def test_does_not_modify_the_input_board():
    board = chess.Board()
    board.push_uci("e2e4")
    fen_before = board.fen()
    find_best_move(board, 3)
    assert board.fen() == fen_before
    assert len(board.move_stack) == 1


def test_returns_none_when_game_is_over():
    move, score, _ = find_best_move(chess.Board("R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1"), 2)
    assert move is None
    assert score == CHECKMATE_SCORE


def test_stats():
    _, _, stats = find_best_move(chess.Board(), 2)
    assert stats["depth"] == 2
    assert stats["nodes"] > 0
    assert 0 < stats["qnodes"] < stats["nodes"]
    assert stats["time"] >= 0
    assert "cutoffs" in stats


def test_rejects_depth_zero():
    with pytest.raises(ValueError):
        find_best_move(chess.Board(), 0)


def test_same_signature_as_minimax():
    # The app/benchmark can call either one the same way.
    board = chess.Board()
    for search in (minimax.find_best_move, alpha_beta.find_best_move):
        move, score, stats = search(board, 1)
        assert isinstance(move, chess.Move)
        assert isinstance(score, int)
        assert "nodes" in stats
