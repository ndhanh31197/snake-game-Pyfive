import pytest

from app import create_app
from apis import gameplay
from core.session_manager import SessionManager


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(gameplay, "session_manager", SessionManager())
    return create_app().test_client()


def test_controls(client):
    state = client.post("/api/game/start", json={"paused": True}).json
    ref = {"session_id": state["session_id"]}
    assert state["status"] == "PAUSED"
    assert client.post("/api/game/tick", json=ref).json["snake"] == state["snake"]
    assert client.post("/api/game/pause", json=ref).json["status"] == "PLAYING"
    for direction, accepted in [("LEFT", False), ("DOWN", True)]:
        result = client.post("/api/game/direction", json=dict(ref, direction=direction))
        assert result.json["accepted"] is accepted
    assert client.post("/api/game/tick", json=ref).json["snake"][0] == [5, 4]
    assert client.delete("/api/game/" + state["session_id"]).json["deleted"]
    assert client.post("/api/game/tick", json=ref).status_code == 404


def test_wrap(client):
    state = client.post("/api/game/start", json={"mode": "WRAP", "difficulty": "HARD"}).json
    assert state["tick_ms"] == 80
    for _ in range(15):
        state = client.post("/api/game/tick", json={"session_id": state["session_id"]}).json
    assert state["snake"][0] == [0, 3]


def test_obstacle_and_score_once(client, monkeypatch):
    saved = []
    monkeypatch.setattr(gameplay, "get_user_by_id", lambda uid: {"id": uid, "username": "Test"})
    monkeypatch.setattr(gameplay, "save_score", lambda summary: saved.append(summary) or {"rank": 1})
    state = client.post("/api/game/start", json={
        "user_id": "3", "mode": "OBSTACLE", "map_id": "practice",
    }).json
    ref = {"session_id": state["session_id"]}
    game = gameplay.session_manager.get_session(state["session_id"])
    game.board.food = (6, 3)
    assert client.post("/api/game/tick", json=ref).json["score"] == 10
    game.board.food = (0, 0)
    for _ in range(5):
        state = client.post("/api/game/tick", json=dict(ref, direction="DOWN")).json
    assert state["death_reason"] == "HIT_OBSTACLE"
    assert state["score_result"]["rank"] == 1
    assert len(saved) == 1 and saved[0]["score"] == 10


@pytest.mark.parametrize("payload", [{"mode": []}, {"difficulty": "abc"}, {"mode": "OBSTACLE"}])
def test_invalid_setup(client, payload):
    assert client.post("/api/game/start", json=payload).status_code == 400
