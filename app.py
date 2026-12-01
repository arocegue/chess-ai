"""Flask web app: play chess against the AI in the browser.

Run from the repo root, then open http://127.0.0.1:5000
    python app.py

The page (templates/index.html + static/js/chess.js) talks to the JSON API
below. There is one shared game on the server, which is fine for running the
app locally for yourself; it is not meant for several players at once.

API (all responses are JSON; errors come back with status 400 and "error"):
    GET  /api/state       current position, legal moves, history, outcome
    POST /api/move        {"uci": "e2e4"}            make a move for the player
    POST /api/ai-move     {search settings}          AI picks a move and plays it
    POST /api/best-move   {search settings}          AI suggests a move, doesn't play it
    POST /api/undo        {"count": 1}               take back moves
    POST /api/reset                                  start a new game
    POST /api/load-fen    {"fen": "..."}             set up a position

Search settings: {"algorithm": "alpha_beta" | "minimax",
                  "evaluation": "enhanced" | "material",
                  "depth": 1-5, "quiescence": true | false}
"""

import chess
from flask import Flask, jsonify, render_template, request

from ai import alpha_beta, minimax
from ai.evaluation import CHECKMATE_SCORE, static_eval, static_material
from chess_engine.game import ChessGame

app = Flask(__name__)

game = ChessGame()

ALGORITHMS = {
    "alpha_beta": alpha_beta.find_best_move,
    "minimax": minimax.find_best_move,
}

EVALUATIONS = {
    "enhanced": static_eval,      # material + piece-square tables
    "material": static_material,  # material only
}

# Plain minimax gets very slow quickly (see benchmark/compare_search.py),
# so it is capped lower to keep the app from freezing for minutes.
MAX_DEPTH = {
    "alpha_beta": 5,
    "minimax": 3,
}


class BadRequest(Exception):
    """Raised for invalid input; turned into a 400 JSON response."""


@app.errorhandler(BadRequest)
def handle_bad_request(error):
    return jsonify({"error": str(error)}), 400


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def san_history(board: chess.Board) -> list[str]:
    """The game's moves in standard notation (e.g. "Nf3"), from its starting position."""
    replay = board.root()
    moves = []
    for move in board.move_stack:
        moves.append(replay.san(move))
        replay.push(move)
    return moves


def state_response(**extra):
    """The current game state as JSON, plus any extra fields."""
    board = game.board
    state = game.get_state()
    state["san_history"] = san_history(board)
    state["last_move"] = board.peek().uci() if board.move_stack else None
    state["check_square"] = (
        chess.square_name(board.king(board.turn)) if board.is_check() else None
    )
    state.update(extra)
    return jsonify(state)


def request_data() -> dict:
    return request.get_json(silent=True) or {}


def describe_score(score: int, depth: int) -> str:
    """Human-readable score: "+1.25" (pawns, White's view) or "#3" / "#-2" for mate."""
    if abs(score) >= CHECKMATE_SCORE:
        # Mate scores are CHECKMATE_SCORE + search depth remaining when it was found.
        plies = max(1, depth - (abs(score) - CHECKMATE_SCORE))
        moves = (plies + 1) // 2
        return f"#{moves}" if score > 0 else f"#-{moves}"
    return f"{score / 100:+.2f}"


def run_search(settings: dict) -> tuple[chess.Move, dict]:
    """Run the AI on the current position with the requested settings."""
    algorithm = settings.get("algorithm", "alpha_beta")
    evaluation = settings.get("evaluation", "enhanced")
    use_quiescence = bool(settings.get("quiescence", True))

    if algorithm not in ALGORITHMS:
        raise BadRequest(f"Unknown algorithm: {algorithm}")
    if evaluation not in EVALUATIONS:
        raise BadRequest(f"Unknown evaluation: {evaluation}")
    try:
        depth = int(settings.get("depth", 4))
    except (TypeError, ValueError):
        raise BadRequest("Depth must be a number") from None
    if not 1 <= depth <= MAX_DEPTH[algorithm]:
        raise BadRequest(f"Depth for {algorithm} must be between 1 and {MAX_DEPTH[algorithm]}")
    if game.is_game_over():
        raise BadRequest("The game is over")

    board = game.get_board()
    move, score, stats = ALGORITHMS[algorithm](
        board, depth, evaluate=EVALUATIONS[evaluation], use_quiescence=use_quiescence
    )

    search = {
        "move": move.uci(),
        "san": board.san(move),
        "score": score,
        "score_text": describe_score(score, depth),
        "nodes": stats["nodes"],
        "qnodes": stats["qnodes"],
        "time": round(stats["time"], 3),
        "depth": depth,
        "algorithm": algorithm,
        "evaluation": evaluation,
        "quiescence": use_quiescence,
    }
    return move, search


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/state")
def get_state():
    return state_response()


@app.post("/api/move")
def make_move():
    uci = request_data().get("uci")
    if not game.make_move(uci):
        raise BadRequest(f"Illegal move: {uci}")
    return state_response()


@app.post("/api/ai-move")
def ai_move():
    move, search = run_search(request_data())
    if not game.make_move(move.uci()):
        # Only possible if the game was changed by another request while searching.
        raise BadRequest("The position changed while the AI was thinking")
    return state_response(search=search)


@app.post("/api/best-move")
def best_move():
    _, search = run_search(request_data())
    return state_response(search=search)


@app.post("/api/undo")
def undo():
    try:
        count = int(request_data().get("count", 1))
    except (TypeError, ValueError):
        raise BadRequest("Count must be a number") from None
    for _ in range(max(0, count)):
        if not game.undo_move():
            break
    return state_response()


@app.post("/api/reset")
def reset():
    game.reset_game()
    return state_response()


@app.post("/api/load-fen")
def load_fen():
    fen = (request_data().get("fen") or "").strip()
    try:
        game.load_fen(fen)
    except ValueError as error:
        raise BadRequest(f"Invalid FEN: {error}") from None
    return state_response()


if __name__ == "__main__":
    app.run(debug=True)
