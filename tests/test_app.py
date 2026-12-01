import chess
import pytest

import app as app_module

FAST = {"algorithm": "alpha_beta", "evaluation": "enhanced", "depth": 2, "quiescence": True}


@pytest.fixture
def client():
    app_module.game.reset_game()
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as test_client:
        yield test_client
    app_module.game.reset_game()


def test_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b'id="chessboard"' in response.data


def test_state(client):
    data = client.get("/api/state").get_json()
    assert data["fen"] == chess.STARTING_FEN
    assert data["turn"] == "white"
    assert len(data["legal_moves"]) == 20
    assert data["san_history"] == []
    assert data["last_move"] is None


def test_player_move(client):
    data = client.post("/api/move", json={"uci": "e2e4"}).get_json()
    assert data["turn"] == "black"
    assert data["san_history"] == ["e4"]
    assert data["last_move"] == "e2e4"


def test_illegal_move_is_rejected(client):
    response = client.post("/api/move", json={"uci": "e2e5"})
    assert response.status_code == 400
    assert "Illegal move" in response.get_json()["error"]
    assert client.get("/api/state").get_json()["san_history"] == []


def test_ai_move_plays_a_legal_move(client):
    client.post("/api/move", json={"uci": "e2e4"})
    data = client.post("/api/ai-move", json=FAST).get_json()
    assert data["turn"] == "white"
    assert len(data["san_history"]) == 2
    search = data["search"]
    assert search["san"] == data["san_history"][-1]
    assert search["nodes"] > 0
    assert search["depth"] == 2


@pytest.mark.parametrize("algorithm", ["alpha_beta", "minimax"])
@pytest.mark.parametrize("evaluation", ["enhanced", "material"])
def test_all_settings_work(client, algorithm, evaluation):
    settings = {"algorithm": algorithm, "evaluation": evaluation, "depth": 1, "quiescence": False}
    response = client.post("/api/ai-move", json=settings)
    assert response.status_code == 200
    assert response.get_json()["search"]["algorithm"] == algorithm


def test_ai_delivers_mate_in_one(client):
    client.post("/api/load-fen", json={"fen": "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"})
    data = client.post("/api/ai-move", json=FAST).get_json()
    assert data["search"]["move"] == "a1a8"
    assert data["search"]["score_text"] == "#1"
    assert data["game_over"] is True
    assert data["outcome"]["winner"] == "white"
    assert data["outcome"]["termination"] == "checkmate"


def test_best_move_does_not_play_it(client):
    data = client.post("/api/best-move", json=FAST).get_json()
    assert data["san_history"] == []
    assert data["fen"] == chess.STARTING_FEN
    assert data["search"]["move"] in data["legal_moves"]


def test_ai_move_after_game_over_is_rejected(client):
    client.post("/api/load-fen", json={"fen": "R5k1/5ppp/8/8/8/8/8/6K1 b - - 1 1"})
    response = client.post("/api/ai-move", json=FAST)
    assert response.status_code == 400
    assert "over" in response.get_json()["error"]


@pytest.mark.parametrize("settings, message", [
    ({"algorithm": "random"}, "Unknown algorithm"),
    ({"evaluation": "magic"}, "Unknown evaluation"),
    ({"depth": "deep"}, "Depth must be a number"),
    ({"depth": 0}, "between 1 and 5"),
    ({"algorithm": "minimax", "depth": 4}, "between 1 and 3"),
])
def test_bad_search_settings_are_rejected(client, settings, message):
    response = client.post("/api/ai-move", json=settings)
    assert response.status_code == 400
    assert message in response.get_json()["error"]


def test_undo(client):
    client.post("/api/move", json={"uci": "e2e4"})
    client.post("/api/move", json={"uci": "e7e5"})
    data = client.post("/api/undo", json={"count": 2}).get_json()
    assert data["fen"] == chess.STARTING_FEN

    # Undoing more moves than were played just stops at the start.
    data = client.post("/api/undo", json={"count": 3}).get_json()
    assert data["fen"] == chess.STARTING_FEN


def test_reset(client):
    client.post("/api/move", json={"uci": "e2e4"})
    data = client.post("/api/reset", json={}).get_json()
    assert data["fen"] == chess.STARTING_FEN


def test_load_fen(client):
    fen = "4k3/8/8/8/8/8/8/3QK3 b - - 0 1"
    data = client.post("/api/load-fen", json={"fen": fen}).get_json()
    assert data["fen"] == fen
    assert data["turn"] == "black"


@pytest.mark.parametrize("fen", ["", "not a fen", "8/8/8/8/8/8/8/8 w - - 0 1"])
def test_invalid_fen_is_rejected(client, fen):
    response = client.post("/api/load-fen", json={"fen": fen})
    assert response.status_code == 400
    assert "Invalid FEN" in response.get_json()["error"]


def test_check_square_is_reported(client):
    client.post("/api/load-fen", json={"fen": "4k3/8/8/8/8/8/8/R3K3 w - - 0 1"})
    data = client.post("/api/move", json={"uci": "a1a8"}).get_json()
    assert data["check_square"] == "e8"


def test_history_from_loaded_position_uses_standard_notation(client):
    client.post("/api/load-fen", json={"fen": "4k3/8/8/8/8/8/8/R3K3 w - - 0 1"})
    data = client.post("/api/move", json={"uci": "a1a8"}).get_json()
    assert data["san_history"] == ["Ra8+"]
