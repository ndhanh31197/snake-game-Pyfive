"""Kiểm thử trang và API cài đặt, không cần MySQL đang chạy."""

import pytest

from app import create_app
from core.constants import DEFAULT_SETTINGS
from services import settings_service


@pytest.fixture()
def database(monkeypatch):
    rows = {}

    def query_one(sql, params):
        assert sql == "SELECT * FROM settings WHERE user_id = %s"
        return rows.get(params[0])

    def execute(sql, params):
        assert "ON DUPLICATE KEY UPDATE" in sql
        assert sql.count("%s") == 5
        user_id, theme, grid_size, show_grid, sound_on = params
        rows[user_id] = {
            "user_id": user_id,
            "theme": theme,
            "grid_size": grid_size,
            "show_grid": int(show_grid),
            "sound_on": int(sound_on),
        }
        return 1

    monkeypatch.setattr(settings_service, "query_one", query_one)
    monkeypatch.setattr(settings_service, "execute", execute)
    return rows


@pytest.fixture()
def client(database):
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_page_and_assets(client):
    response = client.get("/settings")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Luật chơi" in html
    for asset in ("settings.css", "settings.js", "sound.js"):
        assert f"settings/{asset}" in html
        assert client.get(f"/static/settings/{asset}").status_code == 200


def test_missing_settings_return_defaults(client):
    response = client.get("/api/settings?user_id=7")
    assert response.status_code == 200
    assert response.get_json() == {"user_id": 7, **DEFAULT_SETTINGS}


def test_save_read_partial_update_and_reset(client, database):
    response = client.put("/api/settings", json={
        "user_id": 7, "theme": "dark", "grid_size": 25,
        "show_grid": False, "sound_on": False,
    })
    assert response.status_code == 200
    assert database[7]["theme"] == "dark"
    assert response.get_json()["ok"] is True
    assert client.get("/api/settings?user_id=7").get_json() == response.get_json()["settings"]

    partial = client.put("/api/settings", json={"user_id": 7, "sound_on": True})
    assert partial.status_code == 200
    assert partial.get_json()["settings"]["grid_size"] == 25
    assert partial.get_json()["settings"]["show_grid"] is False
    assert partial.get_json()["settings"]["sound_on"] is True

    reset = client.post("/api/settings/reset", json={"user_id": 7})
    assert reset.status_code == 200
    assert reset.get_json() == {"user_id": 7, **DEFAULT_SETTINGS}
    assert client.get("/api/settings?user_id=7").get_json() == reset.get_json()
    assert client.get("/api/settings?user_id=1").get_json() == {"user_id": 1, **DEFAULT_SETTINGS}


@pytest.mark.parametrize("data", [
    {}, {"theme": "blue"}, {"theme": []}, {"grid_size": 10},
    {"grid_size": True}, {"grid_size": "20"}, {"show_grid": 1},
    {"sound_on": "false"}, {"user_id": 0, "theme": "dark"},
    {"user_id": True, "theme": "dark"}, {"unknown": 1},
])
def test_invalid_updates_do_not_write(client, database, data):
    response = client.put("/api/settings", json=data)
    assert response.status_code == 400
    assert "error" in response.get_json()
    assert database == {}


def test_invalid_requests_and_default_user(client):
    assert client.get("/api/settings?user_id=abc").status_code == 400
    assert client.put("/api/settings", data="{", content_type="application/json").status_code == 400
    assert client.post("/api/settings/reset", json=["bad"]).status_code == 400
    assert client.post("/api/settings/reset", data="{", content_type="application/json").status_code == 400
    response = client.post("/api/settings/reset")
    assert response.get_json() == {"user_id": 1, **DEFAULT_SETTINGS}


def test_database_failure_returns_json_error(client, monkeypatch):
    def fail(*_args):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(settings_service, "query_one", fail)
    response = client.get("/api/settings")
    assert response.status_code == 500
    assert "error" in response.get_json()
