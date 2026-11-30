from pathlib import Path
from fastapi.testclient import TestClient

from backend.config import settings
from backend.llm.client import LLMUnavailableError
from backend.main import create_app

WORLD_PATH = Path(__file__).resolve().parent.parent / "world.yaml"


def _make_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "test_game.db"
    app = create_app(world_path=WORLD_PATH, db_path=db_path)
    return TestClient(app)


def test_health_endpoint(tmp_path: Path):
    client = _make_client(tmp_path)
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"ok": True}


def test_new_game_and_persistence_across_restart(tmp_path: Path):
    db_path = tmp_path / "persist.db"
    app1 = create_app(world_path=WORLD_PATH, db_path=db_path)
    client1 = TestClient(app1)

    res_new = client1.post("/api/new", json={"session_id": "g1"})
    assert res_new.status_code == 200
    data_new = res_new.json()
    assert data_new["state"]["room"] == "courtyard"
    assert data_new["state"]["status"] == "playing"

    res_turn = client1.post("/api/turn", json={"session_id": "g1", "input": "take the lantern and go north"})
    assert res_turn.status_code == 200
    data_turn = res_turn.json()
    assert len(data_turn["actions"]) == 2
    assert all(a["valid"] for a in data_turn["actions"])
    assert data_turn["state"]["room"] == "foyer"
    assert "lantern" in data_turn["state"]["inventory"]

    # Simulate app restart with a fresh FastAPI instance pointing to the same SQLite DB
    app2 = create_app(world_path=WORLD_PATH, db_path=db_path)
    client2 = TestClient(app2)
    res_look = client2.post("/api/turn", json={"session_id": "g1", "input": "look around"})
    assert res_look.status_code == 200
    assert res_look.json()["state"]["room"] == "foyer"
    assert "lantern" in res_look.json()["state"]["inventory"]


def test_invalid_action_returns_200_with_valid_false(tmp_path: Path):
    client = _make_client(tmp_path)
    client.post("/api/new", json={"session_id": "g2"})

    res = client.post("/api/turn", json={"session_id": "g2", "input": "go west"})
    assert res.status_code == 200
    body = res.json()
    assert len(body["actions"]) == 1
    assert body["actions"][0]["valid"] is False
    assert body["state"]["room"] == "courtyard"


def test_malformed_request_returns_400(tmp_path: Path):
    client = _make_client(tmp_path)
    res = client.post("/api/turn", json={"session_id": ""})
    assert res.status_code == 400


def test_unknown_session_returns_404(tmp_path: Path):
    client = _make_client(tmp_path)
    res = client.post("/api/turn", json={"session_id": "does_not_exist", "input": "look"})
    assert res.status_code == 404


def test_clarification_returns_no_state_change(tmp_path: Path):
    client = _make_client(tmp_path)
    new_res = client.post("/api/new", json={"session_id": "g3"})
    initial_state = new_res.json()["state"]

    res = client.post("/api/turn", json={"session_id": "g3", "input": "use it"})
    assert res.status_code == 200
    body = res.json()
    assert body["needs_clarification"] is True
    assert body["actions"] == []
    assert body["state"] == initial_state


def test_valid_single_action_and_first_invalid_stops_later(tmp_path: Path):
    client = _make_client(tmp_path)
    client.post("/api/new", json={"session_id": "g_seq"})

    # Valid single action
    res1 = client.post("/api/turn", json={"session_id": "g_seq", "input": "take lantern"})
    assert res1.status_code == 200
    assert len(res1.json()["actions"]) == 1
    assert res1.json()["actions"][0]["valid"] is True
    assert "lantern" in res1.json()["state"]["inventory"]

    # Multi-action where first is invalid -> second must NOT execute
    res2 = client.post("/api/turn", json={"session_id": "g_seq", "input": "go west and go north"})
    assert res2.status_code == 200
    body2 = res2.json()
    assert len(body2["actions"]) == 1
    assert body2["actions"][0]["valid"] is False
    assert body2["state"]["room"] == "courtyard"


def test_ended_game_returns_200_and_unchanged_state(tmp_path: Path):
    db_path = tmp_path / "ended.db"
    app = create_app(world_path=WORLD_PATH, db_path=db_path)
    client = TestClient(app)

    # Won game
    client.post("/api/new", json={"session_id": "g_won"})
    state = app.state.db.load_session("g_won")
    state.status = "won"
    state.flags["amulet_placed"] = True
    app.state.db.save_session("g_won", state)

    res = client.post("/api/turn", json={"session_id": "g_won", "input": "go north"})
    assert res.status_code == 200
    body = res.json()
    assert body["actions"] == []
    assert body["state"]["status"] == "won"
    assert "already over" in body["narration"].lower()

    # Lost game
    client.post("/api/new", json={"session_id": "g_lost"})
    lost_state = app.state.db.load_session("g_lost")
    lost_state.status = "lost"
    lost_state.health = 0
    app.state.db.save_session("g_lost", lost_state)

    res_lost = client.post("/api/turn", json={"session_id": "g_lost", "input": "look"})
    assert res_lost.status_code == 200
    assert res_lost.json()["actions"] == []
    assert res_lost.json()["state"]["status"] == "lost"
    assert "already over" in res_lost.json()["narration"].lower()


def test_llm_unavailable_returns_503_without_mutating_state(tmp_path: Path, monkeypatch):
    client = _make_client(tmp_path)
    initial_state = client.post("/api/new", json={"session_id": "g_503"}).json()["state"]

    monkeypatch.setattr(settings, "mock_llm", False)

    def _raise(*args, **kwargs):
        raise LLMUnavailableError("Connection refused")

    monkeypatch.setattr("backend.api.routes.parse_player_input", _raise)

    res = client.post("/api/turn", json={"session_id": "g_503", "input": "take lantern"})
    assert res.status_code == 503

    # Verify state is still unchanged
    monkeypatch.undo()
    check = client.post("/api/turn", json={"session_id": "g_503", "input": "look"})
    assert check.status_code == 200
    assert check.json()["state"] == initial_state
