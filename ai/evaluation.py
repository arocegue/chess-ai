"""Heuristic evaluation: how good is a position, without looking ahead?

Every function here scores from White's point of view:
    positive = good for White, negative = good for Black, 0 = equal.

Two versions are provided so they can be compared in the benchmark:
  * basic:    material only.
  * enhanced: material + piece-square tables (where each piece stands).

Each comes in two forms:
  * evaluate_material(board) / evaluate_board(board)
        Safe for any position: they first check whether the game is over
        (checkmate, stalemate, draws). Use these outside the search, e.g. to
        show an evaluation in the app.
  * static_material(board) / static_eval(board)
        Faster: they assume the game is not over and skip that check. The
        search uses these, because it already detects checkmate and stalemate
        itself while generating moves. static_eval is the search's default.
"""

from typing import Callable

import chess

# Any function that takes a board and returns a score (White's point of view).
EvaluationFunction = Callable[[chess.Board], int]

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 300,
    chess.BISHOP: 300,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0  # The king is never captured; checkmate is handled separately.
}

CHECKMATE_SCORE = 100_000

# "Contempt": how much the AI dislikes a draw, in centipawns (100 = one pawn).
# The search scores a draw as slightly bad for the side the AI is playing, so
# when several moves look equal it prefers to keep playing instead of drawing,
# e.g. by repeating moves. It still accepts a draw when the alternative is
# worse than this. Set to 0 to treat draws as exactly equal.
CONTEMPT = 20


# ---------------------------------------------------------------------------
# Piece-square tables
#
# A small bonus/penalty (in centipawns, 100 = one pawn) for a piece standing
# on each square. They encode simple chess knowledge: knights belong in the
# centre, pawns should advance, the king should stay safe behind its pawns
# until the endgame, and so on.
#
# Values are taken from Tomasz Michniewski's "Simplified Evaluation Function",
# Chess Programming Wiki: https://www.chessprogramming.org/Simplified_Evaluation_Function
#
# Each table is written the way the board looks from White's side:
# the first row is rank 8, the last row is rank 1, files a -> h left to right.
# ---------------------------------------------------------------------------

PAWN_TABLE = [
     0,   0,   0,   0,   0,   0,   0,   0,
    50,  50,  50,  50,  50,  50,  50,  50,
    10,  10,  20,  30,  30,  20,  10,  10,
     5,   5,  10,  25,  25,  10,   5,   5,
     0,   0,   0,  20,  20,   0,   0,   0,
     5,  -5, -10,   0,   0, -10,  -5,   5,
     5,  10,  10, -20, -20,  10,  10,   5,
     0,   0,   0,   0,   0,   0,   0,   0,
]

KNIGHT_TABLE = [
    -50, -40, -30, -30, -30, -30, -40, -50,
    -40, -20,   0,   0,   0,   0, -20, -40,
    -30,   0,  10,  15,  15,  10,   0, -30,
    -30,   5,  15,  20,  20,  15,   5, -30,
    -30,   0,  15,  20,  20,  15,   0, -30,
    -30,   5,  10,  15,  15,  10,   5, -30,
    -40, -20,   0,   5,   5,   0, -20, -40,
    -50, -40, -30, -30, -30, -30, -40, -50,
]

BISHOP_TABLE = [
    -20, -10, -10, -10, -10, -10, -10, -20,
    -10,   0,   0,   0,   0,   0,   0, -10,
    -10,   0,   5,  10,  10,   5,   0, -10,
    -10,   5,   5,  10,  10,   5,   5, -10,
    -10,   0,  10,  10,  10,  10,   0, -10,
    -10,  10,  10,  10,  10,  10,  10, -10,
    -10,   5,   0,   0,   0,   0,   5, -10,
    -20, -10, -10, -10, -10, -10, -10, -20,
]

ROOK_TABLE = [
     0,   0,   0,   0,   0,   0,   0,   0,
     5,  10,  10,  10,  10,  10,  10,   5,
    -5,   0,   0,   0,   0,   0,   0,  -5,
    -5,   0,   0,   0,   0,   0,   0,  -5,
    -5,   0,   0,   0,   0,   0,   0,  -5,
    -5,   0,   0,   0,   0,   0,   0,  -5,
    -5,   0,   0,   0,   0,   0,   0,  -5,
     0,   0,   0,   5,   5,   0,   0,   0,
]

QUEEN_TABLE = [
    -20, -10, -10,  -5,  -5, -10, -10, -20,
    -10,   0,   0,   0,   0,   0,   0, -10,
    -10,   0,   5,   5,   5,   5,   0, -10,
     -5,   0,   5,   5,   5,   5,   0,  -5,
      0,   0,   5,   5,   5,   5,   0,  -5,
    -10,   5,   5,   5,   5,   5,   0, -10,
    -10,   0,   5,   0,   0,   0,   0, -10,
    -20, -10, -10,  -5,  -5, -10, -10, -20,
]

# Middlegame: stay castled behind the pawns.
KING_MIDDLEGAME_TABLE = [
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
     20,  20,   0,   0,   0,   0,  20,  20,
     20,  30,  10,   0,   0,  10,  30,  20,
]

# Endgame: few pieces left, so the king becomes an active piece and should centralise.
KING_ENDGAME_TABLE = [
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10,   0,   0, -10, -20, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -30,   0,   0,   0,   0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50,
]

PIECE_SQUARE_TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
}


def table_index(square: chess.Square, color: chess.Color) -> int:
    """Convert a python-chess square into an index into the tables above.

    python-chess numbers squares a1 = 0 ... h8 = 63, but the tables are
    written with rank 8 first. For White we flip the rank; for Black the
    board is seen from the other side, so the square number already lines up.
    This lets both colours share one set of tables.
    """
    if color == chess.WHITE:
        return chess.square_mirror(square)
    return square


# ---------------------------------------------------------------------------
# Precomputed lookup tables (for speed)
#
# The search evaluates tens of thousands of positions per move, and profiling
# showed most of the search time was spent in the evaluation. So we do the
# repeated work once, when this file is imported: for each colour and piece
# type we build a list of 64 numbers, indexed directly by the python-chess
# square, holding piece value + square bonus already added together.
# Scoring a piece during the search is then a single list lookup.
# ---------------------------------------------------------------------------

def _build_lookup(table: list[int], color: chess.Color, piece_value: int = 0) -> list[int]:
    return [piece_value + table[table_index(square, color)] for square in chess.SQUARES]


# PIECE_LOOKUP[color][piece_type][square] = piece value + square bonus
PIECE_LOOKUP = {
    color: {
        piece_type: _build_lookup(table, color, PIECE_VALUES[piece_type])
        for piece_type, table in PIECE_SQUARE_TABLES.items()
    }
    for color in chess.COLORS
}

# KING_..._LOOKUP[color][square] = square bonus (the king has no material value)
KING_MIDDLEGAME_LOOKUP = {color: _build_lookup(KING_MIDDLEGAME_TABLE, color) for color in chess.COLORS}
KING_ENDGAME_LOOKUP = {color: _build_lookup(KING_ENDGAME_TABLE, color) for color in chess.COLORS}


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------

def terminal_score(board: chess.Board) -> int | None:
    """Score a finished game: +/-CHECKMATE_SCORE for a win, 0 for a draw.

    Returns None if the game is still in progress. Checks every rule
    python-chess knows (checkmate, stalemate, insufficient material,
    75-move rule, fivefold repetition), so it is thorough but slow.
    """
    outcome = board.outcome()
    if outcome is None:
        return None
    if outcome.winner == chess.WHITE:
        return CHECKMATE_SCORE
    if outcome.winner == chess.BLACK:
        return -CHECKMATE_SCORE
    return 0  # stalemate, insufficient material, 75-move rule, ...


def draw_score_for(ai_color: chess.Color, contempt: int = CONTEMPT) -> int:
    """The score (White's point of view) the search gives to any draw.

    A draw counts as slightly bad for the side the AI is playing: negative
    when the AI is White, positive when the AI is Black. See CONTEMPT.
    """
    return -contempt if ai_color == chess.WHITE else contempt


def no_legal_moves_score(board: chess.Board, depth_remaining: int = 0, draw_score: int = 0) -> int:
    """Score a position where the side to move has no legal moves.

    That is checkmate if they are in check, otherwise stalemate (a draw,
    scored as `draw_score`). The search calls this when it finds no moves,
    instead of calling the slower board.outcome() on every position.

    depth_remaining: a mate found with more search depth left happened
    sooner, so it gets a slightly bigger score. This makes the AI pick the
    fastest mate, and the losing side delay mate as long as possible.
    Without it, mate-in-1 and mate-in-3 look identical and the AI may
    never actually finish the game.
    """
    if not board.is_check():
        return draw_score  # stalemate

    mate_score = CHECKMATE_SCORE + depth_remaining
    # The side to move is the one that has been checkmated.
    return -mate_score if board.turn == chess.WHITE else mate_score


def is_search_draw(board: chess.Board) -> bool:
    """Draws the search checks at every position it visits.

    * Insufficient material, e.g. king vs king: nobody can ever win.
    * Repetition: this exact position has already occurred, either earlier
      in the game or earlier along the line being searched. The official rule
      needs three repetitions before a draw can be claimed, but a position
      that has repeated once can simply be repeated again, so chess engines
      treat the first repetition as a draw.

    Without the repetition check, going round in circles costs nothing, and
    the AI can shuffle pieces back and forth forever (e.g. Rg1 Rg8 Rh1 Rh8).
    With it, a repetition is scored as a draw (see draw_score_for): the AI
    avoids it unless it is losing, in which case it may aim for it.
    """
    return board.is_insufficient_material() or board.is_repetition(2)


def calculate_material(board: chess.Board, color: chess.Color) -> int:
    """Calculate the total material value for a given player."""
    total_material = 0

    for piece_type, value in PIECE_VALUES.items():
        count = chess.popcount(board.pieces_mask(piece_type, color))
        total_material += count * value

    return total_material


def is_endgame(board: chess.Board) -> bool:
    """Endgame rule from the Simplified Evaluation Function:
    both sides have no queen, or every side with a queen has at most one
    minor piece (knight/bishop) and nothing else besides pawns.

    Uses bitboards (one 64-bit number per piece type, one bit per square)
    and popcount (number of 1-bits) to count pieces quickly.
    """
    for color in chess.COLORS:
        mine = board.occupied_co[color]
        queens = chess.popcount(board.queens & mine)
        if queens == 0:
            continue
        rooks = chess.popcount(board.rooks & mine)
        minors = chess.popcount((board.knights | board.bishops) & mine)
        if queens > 1 or rooks > 0 or minors > 1:
            return False
    return True


# ---------------------------------------------------------------------------
# Fast evaluations for the search (assume the game is not over)
# ---------------------------------------------------------------------------

def static_material(board: chess.Board) -> int:
    """Basic: material difference only. Does not check for game over."""
    return calculate_material(board, chess.WHITE) - calculate_material(board, chess.BLACK)


def static_eval(board: chess.Board) -> int:
    """Enhanced: material + piece-square tables. Does not check for game over.

    This is the default evaluation used by minimax and alpha-beta.
    """
    king_lookup = KING_ENDGAME_LOOKUP if is_endgame(board) else KING_MIDDLEGAME_LOOKUP
    score = 0

    for color, sign in ((chess.WHITE, 1), (chess.BLACK, -1)):
        side_total = 0

        for piece_type, lookup in PIECE_LOOKUP[color].items():
            # scan_reversed yields the square of every 1-bit, i.e. every piece of this type
            for square in chess.scan_reversed(board.pieces_mask(piece_type, color)):
                side_total += lookup[square]

        king_square = board.king(color)
        if king_square is not None:
            side_total += king_lookup[color][king_square]

        score += sign * side_total

    return score


# ---------------------------------------------------------------------------
# Safe evaluations (check for game over first)
# ---------------------------------------------------------------------------

def evaluate_material(board: chess.Board) -> int:
    """Basic evaluation: material difference only (White minus Black).

    Weakness: every quiet move scores the same, so at low depth the AI just
    plays the first legal move it finds (e.g. Nh3 from the starting position).
    """
    score = terminal_score(board)
    if score is not None:
        return score
    return static_material(board)


def evaluate_board(board: chess.Board) -> int:
    """Enhanced evaluation: material + piece-square tables (White minus Black)."""
    score = terminal_score(board)
    if score is not None:
        return score
    return static_eval(board)
