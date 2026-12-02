import shutil

import chess
import pytest

from unittest.mock import Mock

from ai.evaluation import static_material
from benchmark import stockfish as stockfish_module

from benchmark.stockfish import (
    STOCKFISH_PATH,
    StockfishEngine,
    calculate_centipawn_loss,
    compare_with_stockfish
)

@pytest.fixture
def stockfish():
    path = shutil.which(STOCKFISH_PATH)

    if path is None:
        pytest.skip("Stockfish executable is not installed or configured")

    engine = StockfishEngine(path=path)

    try:
        yield engine
    finally:
        engine.close()

@pytest.mark.parametrize(
    "best_score, candidate_score, turn, expected",
    [
        (100, 40, chess.WHITE, 60),
        (-100, -40, chess.BLACK, 60),
        (25, 10, chess.WHITE, 15),
        (100, 100, chess.WHITE, 0),
        (19, 25, chess.WHITE, 0),
        (-19, -25, chess.BLACK, 0),
        (0, -50, chess.WHITE, 50),
        (0, 50, chess.BLACK, 50),
        (None, 100, chess.WHITE, None),
        (-100, None, chess.BLACK, None),
        (None, None, chess.WHITE, None),
        (50, -50, chess.WHITE, 100),
        (-50, 50, chess.BLACK, 100)
    ]
)
def test_calculate_centipawn_loss(
    best_score,
    candidate_score,
    turn,
    expected
):
    result = calculate_centipawn_loss(
        best_score,
        candidate_score,
        turn
    )

    assert result == expected

def test_get_best_move_starting_position(stockfish):
    board = chess.Board()

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    move = stockfish.get_best_move(board, depth=5)

    assert isinstance(move, chess.Move)
    assert move in board.legal_moves

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_get_best_move_black_to_move(stockfish):
    board = chess.Board()
    board.push_uci("e2e4")

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    move = stockfish.get_best_move(board, depth=5)

    assert board.turn == chess.BLACK
    assert isinstance(move, chess.Move)
    assert move in board.legal_moves

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_get_best_move_game_over(stockfish):
    board = chess.Board()

    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.push_uci(uci)

    assert board.is_checkmate()
    assert stockfish.get_best_move(board) is None

def test_get_best_move_invalid_depth(stockfish):
    board = chess.Board()

    with pytest.raises(ValueError):
        stockfish.get_best_move(board, depth=0)

def test_analyse_position_starting_position(stockfish):
    board = chess.Board()

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    result = stockfish.analyse_position(board, depth=5)

    assert result is not None
    assert result["best_move"] is not None
    assert isinstance(result["score_cp"], int)
    assert result["is_mate"] is False
    assert result["mate_in"] is None

    # Verify search statistics
    assert result["nodes"] > 0
    assert result["depth"] == 5
    assert result["time"] >= 0

    # Verify principal variation
    assert result["best_move"] == result["pv"][0]
    assert chess.Move.from_uci(
        result["best_move"]
    ) in board.legal_moves

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_analyse_position_black_to_move(stockfish):
    board = chess.Board()
    board.push_uci("e2e4")

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    result = stockfish.analyse_position(board, depth=5)

    assert result is not None
    assert board.turn == chess.BLACK
    assert isinstance(result["score_cp"], int)
    assert result["is_mate"] is False
    assert result["mate_in"] is None

    assert chess.Move.from_uci(
        result["best_move"]
    ) in board.legal_moves

    assert board.fen() == original_fen
    assert board.move_stack == original_history

@pytest.mark.parametrize(
    "turn, expected_mate",
    [
        (chess.WHITE, 1),
        (chess.BLACK, -1)
    ]
)
def test_analyse_position_forced_mate(
    stockfish,
    turn,
    expected_mate
):
    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    if turn == chess.BLACK:
        board = board.mirror()

    original_fen = board.fen()

    result = stockfish.analyse_position(board, depth=5)

    assert result is not None
    assert result["is_mate"] is True
    assert result["mate_in"] == expected_mate
    assert result["score_cp"] is None

    # Verify the recommended move produces checkmate
    test_board = board.copy()
    test_board.push_uci(result["best_move"])

    assert test_board.is_checkmate()

    # Verify the original board is unchanged
    assert board.fen() == original_fen

def test_analyse_position_game_over(stockfish):
    board = chess.Board()

    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.push_uci(uci)

    assert board.is_checkmate()
    assert stockfish.analyse_position(board) is None

def test_analyse_position_invalid_depth(stockfish):
    board = chess.Board()

    with pytest.raises(ValueError):
        stockfish.analyse_position(board, depth=0)

@pytest.mark.parametrize(
    "previous_moves, candidate_move, turn",
    [
        ([], "e2e4", chess.WHITE),
        ([], "g1f3", chess.WHITE),
        (["e2e4"], "c7c5", chess.BLACK)
    ]
)
def test_evaluate_move_legal_move(
    stockfish,
    previous_moves,
    candidate_move,
    turn
):
    board = chess.Board()

    for uci in previous_moves:
        board.push_uci(uci)

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    move = chess.Move.from_uci(candidate_move)

    result = stockfish.evaluate_move(
        board,
        move,
        depth=5
    )

    assert result is not None
    assert board.turn == turn
    assert result["move"] == candidate_move
    assert result["pv"][0] == candidate_move

    # Verify evaluation
    assert isinstance(result["score_cp"], int)
    assert result["is_mate"] is False
    assert result["mate_in"] is None

    # Verify search statistics
    assert result["nodes"] > 0
    assert result["depth"] == 5
    assert result["time"] >= 0

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_evaluate_move_illegal_move(stockfish):
    board = chess.Board()
    move = chess.Move.from_uci("e2e5")

    with pytest.raises(ValueError):
        stockfish.evaluate_move(board, move)

@pytest.mark.parametrize(
    "turn, candidate_move, expected_mate",
    [
        (chess.WHITE, "g6g7", 1),
        (chess.BLACK, "g3g2", -1)
    ]
)
def test_evaluate_move_forced_mate(
    stockfish,
    turn,
    candidate_move,
    expected_mate
):
    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    if turn == chess.BLACK:
        board = board.mirror()

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    move = chess.Move.from_uci(candidate_move)

    result = stockfish.evaluate_move(
        board,
        move,
        depth=5
    )

    assert result is not None
    assert result["move"] == candidate_move
    assert result["pv"][0] == candidate_move

    # Verify mate evaluation
    assert result["is_mate"] is True
    assert result["mate_in"] == expected_mate
    assert result["score_cp"] is None

    # Verify that the move produces checkmate
    test_board = board.copy()
    test_board.push(move)

    assert test_board.is_checkmate()

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_evaluate_move_game_over(stockfish):
    board = chess.Board()

    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.push_uci(uci)

    assert board.is_checkmate()

    move = chess.Move.from_uci("e2e4")

    assert stockfish.evaluate_move(board, move) is None

def test_evaluate_move_invalid_depth(stockfish):
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")

    with pytest.raises(ValueError):
        stockfish.evaluate_move(
            board,
            move,
            depth=0
        )

@pytest.mark.parametrize(
    "previous_moves, turn",
    [
        ([], chess.WHITE),
        (["e2e4"], chess.BLACK)
    ]
)
def test_compare_with_stockfish_normal_position(
    stockfish,
    previous_moves,
    turn
):
    board = chess.Board()

    for uci in previous_moves:
        board.push_uci(uci)

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    result = compare_with_stockfish(
        board,
        stockfish,
        ai_depth=3,
        stockfish_depth=5
    )

    assert result is not None

    # Verify position information
    assert result["fen"] == original_fen
    assert result["turn"] == (
        "white" if turn == chess.WHITE else "black"
    )

    # Verify search configuration
    assert result["ai_depth"] == 3
    assert result["stockfish_depth"] == 5

    # Verify that both recommendations are legal
    assert chess.Move.from_uci(
        result["ai_move"]
    ) in board.legal_moves

    assert chess.Move.from_uci(
        result["stockfish_move"]
    ) in board.legal_moves

    # Verify move agreement
    assert result["move_agreement"] == (
        result["ai_move"] == result["stockfish_move"]
    )

    # Verify centipawn loss
    expected_cpl = calculate_centipawn_loss(
        result["stockfish_best_score_cp"],
        result["stockfish_candidate_score_cp"],
        turn
    )

    assert result["centipawn_loss"] == expected_cpl
    assert result["centipawn_loss"] is not None
    assert result["centipawn_loss"] >= 0

    # Matching moves should have identical evaluations
    if result["move_agreement"]:
        assert result["centipawn_loss"] == 0

    # Verify performance statistics
    assert result["ai_nodes"] > 0
    assert result["ai_qnodes"] >= 0
    assert result["ai_cutoffs"] >= 0
    assert result["ai_time"] >= 0

    assert result["stockfish_nodes"] > 0
    assert result["stockfish_time"] >= 0

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

@pytest.mark.parametrize(
    "turn, expected_mate",
    [
        (chess.WHITE, 1),
        (chess.BLACK, -1)
    ]
)
def test_compare_with_stockfish_forced_mate(
    stockfish,
    turn,
    expected_mate
):
    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    if turn == chess.BLACK:
        board = board.mirror()

    original_fen = board.fen()
    original_history = board.move_stack.copy()

    result = compare_with_stockfish(
        board,
        stockfish,
        ai_depth=3,
        stockfish_depth=5
    )

    assert result is not None

    # Verify forced-mate evaluations
    assert result["stockfish_best_mate_in"] == expected_mate
    assert result["stockfish_candidate_mate_in"] == expected_mate

    # Mate scores should not be treated as centipawns
    assert result["stockfish_best_score_cp"] is None
    assert result["stockfish_candidate_score_cp"] is None
    assert result["centipawn_loss"] is None

    # Verify that both moves produce checkmate
    ai_board = board.copy()
    ai_board.push_uci(result["ai_move"])

    sf_board = board.copy()
    sf_board.push_uci(result["stockfish_move"])

    assert ai_board.is_checkmate()
    assert sf_board.is_checkmate()

    # Verify move agreement
    assert result["move_agreement"] is True

    # Verify board preservation
    assert board.fen() == original_fen
    assert board.move_stack == original_history

def test_compare_with_stockfish_game_over(stockfish):
    board = chess.Board()

    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.push_uci(uci)

    assert board.is_checkmate()

    assert compare_with_stockfish(
        board,
        stockfish
    ) is None

@pytest.mark.parametrize(
    "ai_depth, stockfish_depth",
    [
        (0, 5),
        (3, 0)
    ]
)
def test_compare_with_stockfish_invalid_depth(
    stockfish,
    ai_depth,
    stockfish_depth
):
    board = chess.Board()

    with pytest.raises(ValueError):
        compare_with_stockfish(
            board,
            stockfish,
            ai_depth=ai_depth,
            stockfish_depth=stockfish_depth
        )

@pytest.mark.parametrize(
    "algorithm, use_move_ordering",
    [
        ("minimax", False),
        ("alpha_beta", True)
    ]
)
def test_compare_algorithm_selection(
    monkeypatch,
    algorithm,
    use_move_ordering
):
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")

    # Simulated Minimax results
    minimax_mock = Mock(return_value=(
        move,
        0,
        {
            "nodes": 100,
            "qnodes": 0,
            "time": 0.01,
            "depth": 2
        }
    ))

    # Simulated Alpha-Beta results
    alpha_beta_mock = Mock(return_value=(
        move,
        0,
        {
            "nodes": 50,
            "qnodes": 0,
            "cutoffs": 10,
            "time": 0.005,
            "depth": 2
        }
    ))

    monkeypatch.setattr(
        stockfish_module,
        "minimax_search",
        minimax_mock
    )

    monkeypatch.setattr(
        stockfish_module,
        "alpha_beta_search",
        alpha_beta_mock
    )

    # Simulated Stockfish engine
    engine = Mock(spec=StockfishEngine)

    engine.analyse_position.return_value = {
        "best_move": "e2e4",
        "nodes": 1000,
        "time": 0.002
    }

    engine.evaluate_move.return_value = {
        "score_cp": 20,
        "mate_in": None
    }

    result = compare_with_stockfish(
        board,
        engine,
        ai_depth=2,
        stockfish_depth=5,
        algorithm=algorithm,
        evaluate=static_material,
        use_quiescence=False,
        use_move_ordering=use_move_ordering
    )

    if algorithm == "minimax":
        minimax_mock.assert_called_once_with(
            board,
            depth=2,
            evaluate=static_material,
            use_quiescence=False
        )

        alpha_beta_mock.assert_not_called()

        assert result["ai_nodes"] == 100
        assert result["ai_cutoffs"] == 0

    else:
        alpha_beta_mock.assert_called_once_with(
            board,
            depth=2,
            evaluate=static_material,
            use_quiescence=False,
            use_move_ordering=True
        )

        minimax_mock.assert_not_called()

        assert result["ai_nodes"] == 50
        assert result["ai_cutoffs"] == 10

    assert result["algorithm"] == algorithm
    assert result["evaluation"] == "static_material"
    assert result["move_agreement"] is True
    assert result["centipawn_loss"] == 0

    # Matching moves should require only one evaluation
    engine.evaluate_move.assert_called_once_with(
        board,
        move,
        depth=5
    )

@pytest.mark.parametrize(
    "algorithm, ordering, expected_error",
    [
        (
            "invalid",
            False,
            "Unsupported algorithm"
        ),
        (
            "minimax",
            True,
            "Minimax does not support move ordering"
        )
    ]
)
def test_compare_invalid_configuration(
    algorithm,
    ordering,
    expected_error
):
    board = chess.Board()
    engine = Mock(spec=StockfishEngine)

    with pytest.raises(
        ValueError,
        match=expected_error
    ):
        compare_with_stockfish(
            board,
            engine,
            algorithm=algorithm,
            use_move_ordering=ordering
        )

    engine.analyse_position.assert_not_called()
    engine.evaluate_move.assert_not_called()