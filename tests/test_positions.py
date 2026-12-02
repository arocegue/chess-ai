from collections import Counter

import chess
import pytest
from benchmark.positions import (
    BenchmarkPosition,
    POSITIONS,
    TACTICAL_PUZZLES,
    ENDGAME_PUZZLES,
    MATE_PUZZLES,
    fen_from_moves,
    fen_from_puzzle
)

EXPECTED_COUNTS = {
    "opening": 8,
    "middlegame": 12,
    "tactical": 8,
    "endgame": 8,
    "mate": 4
}

def test_get_board_valid_position():
    position = POSITIONS[0]
    board = position.get_board()

    assert isinstance(board, chess.Board)
    assert board.is_valid()
    assert board.fen() == chess.STARTING_FEN


def test_get_board_independence():
    position = POSITIONS[0]

    board1 = position.get_board()
    board2 = position.get_board()

    assert board1 is not board2

    board1.push_san("e4")

    assert board1.fen() != board2.fen()
    assert board2.fen() == position.fen


@pytest.mark.parametrize(
    "fen",
    [
        "8/8/8/8/8/8/8/8 w - - 0 1",
        "invalid_fen"
    ]
)
def test_get_board_invalid_position(fen):
    position = BenchmarkPosition(
        id="TEST01",
        name="Invalid Position",
        category="test",
        fen=fen,
        description="Invalid benchmark position",
        source="Test case"
    )

    with pytest.raises(ValueError, match="TEST01"):
        position.get_board()

@pytest.mark.parametrize(
    "moves, expected_fen",
    [
        (
            [],
            chess.STARTING_FEN
        ),
        (
            ["e4"],
            "rnbqkbnr/pppppppp/8/8/4P3/8/"
            "PPPP1PPP/RNBQKBNR b KQkq - 0 1"
        ),
        (
            ["e4", "c5"],
            "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/"
            "PPPP1PPP/RNBQKBNR w KQkq - 0 2"
        )
    ]
)
def test_fen_from_moves_valid(moves, expected_fen):
    assert fen_from_moves(moves) == expected_fen


@pytest.mark.parametrize(
    "move",
    ["e5", "invalid_move"]
)
def test_fen_from_moves_invalid(move):
    with pytest.raises(ValueError, match=move):
        fen_from_moves([move])

@pytest.mark.parametrize(
    "position",
    POSITIONS,
    ids=[position.id for position in POSITIONS]
)
def test_benchmark_position(position):
    board = position.get_board()

    # Validate chess position
    assert board.is_valid()
    assert not board.is_game_over()
    assert board.legal_moves.count() > 0

    # Validate metadata
    assert position.id
    assert position.name
    assert position.description
    assert position.source
    assert position.source_url
    assert position.source_url.startswith("https://")

    assert position.category in EXPECTED_COUNTS

    # Validate mate metadata
    if position.category == "mate":
        assert position.expected_mate_in is not None

        if board.turn == chess.WHITE:
            assert position.expected_mate_in > 0
        else:
            assert position.expected_mate_in < 0
    else:
        assert position.expected_mate_in is None

def test_dataset_category_distribution():
    assert len(POSITIONS) == 40

    categories = Counter(
        position.category
        for position in POSITIONS
    )

    assert categories == Counter(EXPECTED_COUNTS)


def test_dataset_player_distribution():
    turns = Counter(
        position.get_board().turn
        for position in POSITIONS
    )

    assert turns[chess.WHITE] == 20
    assert turns[chess.BLACK] == 20

    # Verify balance within every category
    for category, count in EXPECTED_COUNTS.items():
        category_turns = Counter(
            position.get_board().turn
            for position in POSITIONS
            if position.category == category
        )

        assert category_turns[chess.WHITE] == count // 2
        assert category_turns[chess.BLACK] == count // 2


def test_dataset_unique_positions():
    ids = {
        position.id
        for position in POSITIONS
    }

    fens = {
        position.fen
        for position in POSITIONS
    }

    board_states = {
        " ".join(
            position.get_board().fen().split()[:4]
        )
        for position in POSITIONS
    }

    assert len(ids) == len(POSITIONS)
    assert len(fens) == len(POSITIONS)
    assert len(board_states) == len(POSITIONS)

PUZZLE_CASES = [
    (f"{prefix}{index:02d}", puzzle)
    for prefix, puzzles in [
        ("TA", TACTICAL_PUZZLES),
        ("EG", ENDGAME_PUZZLES),
        ("MT", MATE_PUZZLES)
    ]
    for index, puzzle in enumerate(puzzles, start=1)
]

@pytest.mark.parametrize(
    "position_id, puzzle",
    PUZZLE_CASES,
    ids=[case[0] for case in PUZZLE_CASES]
)
def test_published_puzzle_solution(
    position_id,
    puzzle
):
    position = next(
        p for p in POSITIONS
        if p.id == position_id
    )

    board = position.get_board()

    # Verify puzzle transformation
    expected_fen = fen_from_puzzle(
        puzzle["fen"],
        puzzle["moves"][0]
    )

    assert board.fen() == expected_fen

    # Independently verify transformation
    original_board = chess.Board(puzzle["fen"])
    original_board.push_uci(puzzle["moves"][0])

    assert board.fen() == original_board.fen()

    # Verify source reference
    assert position.source_url == (
        "https://lichess.org/training/"
        + puzzle["puzzle_id"]
    )

    # Verify entire published solution
    attacking_color = board.turn
    solution = puzzle["moves"][1:]

    assert solution

    for uci in solution:
        move = chess.Move.from_uci(uci)

        assert move in board.legal_moves

        board.push(move)

    # Additional forced-mate checks
    if position.category == "mate":
        assert (
            position.expected_mate_in
            == puzzle["expected_mate_in"]
        )

        expected_plies = (
            2 * abs(position.expected_mate_in) - 1
        )

        assert len(solution) == expected_plies
        assert board.is_checkmate()
        assert board.outcome().winner == attacking_color

def can_force_mate(
    board: chess.Board,
    attacker: chess.Color,
    plies: int
) -> bool:

    # Check whether the attacker has won
    if board.is_checkmate():
        return board.turn != attacker

    # Stop at draws or when the search limit is reached
    if plies <= 0 or board.is_game_over():
        return False

    is_attacker_turn = board.turn == attacker

    for move in list(board.legal_moves):
        board.push(move)

        try:
            result = can_force_mate(
                board,
                attacker,
                plies - 1
            )
        finally:
            board.pop()

        # Attacker needs at least one successful move
        if is_attacker_turn and result:
            return True

        # Defender needs only one successful escape
        if not is_attacker_turn and not result:
            return False

    return not is_attacker_turn

@pytest.mark.parametrize(
    "position",
    [
        p for p in POSITIONS
        if p.category == "mate"
    ],
    ids=[
        p.id for p in POSITIONS
        if p.category == "mate"
    ]
)
def test_exact_forced_mate(position):
    board = position.get_board()

    attacker = board.turn
    mate_distance = abs(position.expected_mate_in)

    required_plies = 2 * mate_distance - 1

    # Verify that checkmate can be forced
    assert can_force_mate(
        board,
        attacker,
        required_plies
    )

    # Verify there is no shorter forced mate
    assert not can_force_mate(
        board,
        attacker,
        required_plies - 2
    )

    # Verify that the published first move forces mate
    puzzle = MATE_PUZZLES[
        int(position.id[2:]) - 1
    ]

    board.push_uci(puzzle["moves"][1])

    assert can_force_mate(
        board,
        attacker,
        required_plies - 1
    )