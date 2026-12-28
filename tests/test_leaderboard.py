"""Test Bảng xếp hạng: giả lập database nên không cần bật MySQL."""

from types import SimpleNamespace

import pytest
from flask import Flask

from core.constants import GameStatus
from apis import leaderboard as api
from services import score_service

SUMMARY = {
    "user_id": 1, "player_name": "Hanh", "score": 50, "snake_length": 8,
    "duration_sec": 30, "mode": "CLASSIC", "difficulty": "EASY",
}


@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(api.leaderboard_api_bp, url_prefix="/api")
    return app.test_client()


def fake_query(monkeypatch):
    seen = {}

    def query_all(sql, params):
        seen.update(sql=sql, params=params)
        return []

    monkeypatch.setattr(score_service, "query_all", query_all)
    monkeypatch.setattr(score_service, "query_one", lambda *a: {"best": 0})
    return seen


def use_engine(monkeypatch, engine):
    monkeypatch.setattr(api.session_manager, "get_session", lambda _id: engine)


def make_engine(status=GameStatus.GAME_OVER.value, score=50):
    return SimpleNamespace(status=status, score_result=None,
        get_summary=lambda: {**SUMMARY, "score": score})


def test_get_scores_applies_filters(monkeypatch):
    seen = fake_query(monkeypatch)
    score_service.get_scores("CLASSIC", "EASY", "  Hanh ", user_id=1, limit=5)
    assert seen["params"] == ("CLASSIC", "EASY", "%Hanh%", 1, 5)


def test_get_scores_ignores_invalid_filters(monkeypatch):
    seen = fake_query(monkeypatch)
    result = score_service.get_scores("ABC", "XYZ", "   ")
    assert seen["params"] == (20,)
    assert result == {"records": [], "total": 0, "best_score": 0}


@pytest.mark.parametrize("old_best, is_record", [(40, True), (50, False)])
def test_save_score(monkeypatch, old_best, is_record):
    rows = iter([{"best": old_best}, {"position_no": 2}])
    monkeypatch.setattr(score_service, "query_one", lambda *a: next(rows))
    monkeypatch.setattr(score_service, "execute", lambda *a: 7)
    assert score_service.save_score(SUMMARY) == {
        "id": 7, "rank": 2, "is_new_record": is_record}


@pytest.mark.parametrize("raw, limit", [("0", 1), ("999", 100), ("abc", 20)])
def test_api_clamps_limit(client, monkeypatch, raw, limit):
    seen = fake_query(monkeypatch)
    assert client.get(f"/api/scores?limit={raw}").status_code == 200
    assert seen["params"][-1] == limit


@pytest.mark.parametrize("engine, code", [
    (None, 404),
    (make_engine(status="NOT_OVER"), 400),
    (make_engine(score=0), 400),
])
def test_post_score_rejects(client, monkeypatch, engine, code):
    use_engine(monkeypatch, engine)
    assert client.post("/api/scores", json={"session_id": "a"}).status_code == code


def test_post_score_saves_only_once(client, monkeypatch):
    calls = []
    use_engine(monkeypatch, make_engine())
    monkeypatch.setattr(score_service, "save_score",
                        lambda s: calls.append(s) or {"id": 1})
    for _ in range(2):
        assert client.post("/api/scores", json={"session_id": "a"}).get_json() == {"id": 1}
    assert len(calls) == 1


def test_personal_bests_after_filters(monkeypatch):
    import sqlite3

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_function("DATE_FORMAT", 2, lambda value, fmt: value)
    db.execute("""CREATE TABLE highscores (
        id INTEGER PRIMARY KEY, user_id, player_name, score, duration_sec,
        mode DEFAULT 'CLASSIC', difficulty, snake_length, played_at
    )""")
    db.executemany(
        "INSERT INTO highscores(user_id, player_name, score, duration_sec, difficulty) "
        "VALUES (?, ?, ?, ?, ?)",
        [(1, "An", 100, 30, "HARD"), (1, "An", 100, 15, "HARD"),
         (1, "An", 50, 10, "EASY"), (2, "Binh", 90, 20, "EASY"),
         (3, "Chi", 80, 10, "HARD")],
    )

    def rows(sql, params=()):
        return [dict(row) for row in db.execute(sql.replace("%s", "?"), params)]

    monkeypatch.setattr(score_service, "query_all", rows)
    monkeypatch.setattr(score_service, "query_one", lambda *args: rows(*args)[0])
    assert [r["id"] for r in score_service.get_scores(limit=2)["records"]] == [2, 4]
    easy = score_service.get_scores(difficulty="EASY")
    assert [r["id"] for r in easy["records"]] == [4, 3]
    assert easy["best_score"] == 90
    monkeypatch.setattr(score_service, "execute", lambda *args: 6)
    assert score_service.save_score(dict(SUMMARY, user_id=2, score=40))["rank"] == 1
    db.close()
