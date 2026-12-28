"""Yêu cầu nghiệm thu cài đặt qua HTTP, theo hợp đồng API của dự án."""

import pytest
import pymysql

DEFAULT = {
    "theme": "light", "grid_size": 20, "show_grid": True, "sound_on": True,
}
CUSTOM = {
    "theme": "dark", "grid_size": 25, "show_grid": False, "sound_on": False,
}


def test_new_player_gets_defaults(settings_client):
    response = settings_client.get("/api/settings?user_id=42")
    assert response.status_code == 200
    assert response.get_json() == {"user_id": 42, **DEFAULT}


def test_save_persists_for_player_and_reset_is_isolated(settings_client):
    for user_id in (42, 43):
        response = settings_client.put("/api/settings", json={"user_id": user_id, **CUSTOM})
        assert response.status_code == 200
    assert settings_client.get("/api/settings?user_id=42").get_json() == {"user_id": 42, **CUSTOM}
    response = settings_client.post("/api/settings/reset", json={"user_id": 42})
    assert response.status_code == 200
    assert settings_client.get("/api/settings?user_id=42").get_json() == {"user_id": 42, **DEFAULT}
    assert settings_client.get("/api/settings?user_id=43").get_json() == {"user_id": 43, **CUSTOM}


def test_partial_save_preserves_other_preferences(settings_client):
    settings_client.put("/api/settings", json={"user_id": 42, **CUSTOM})
    response = settings_client.put("/api/settings", json={"user_id": 42, "sound_on": True})
    assert response.status_code == 200
    assert settings_client.get("/api/settings?user_id=42").get_json() == {
        "user_id": 42, **CUSTOM, "sound_on": True,
    }


def test_save_returns_documented_response(settings_client):
    response = settings_client.put("/api/settings", json={"user_id": 42, **CUSTOM})
    assert response.status_code == 200
    assert response.get_json() == {"ok": True, "settings": {"user_id": 42, **CUSTOM}}
    assert settings_client.get("/api/settings?user_id=42").get_json() == {"user_id": 42, **CUSTOM}


@pytest.mark.parametrize("change", [
    {"theme": "blue"}, {"grid_size": 16}, {"grid_size": True},
    {"show_grid": "false"}, {"sound_on": 1}, {"user_id": 0},
])
def test_invalid_input_does_not_modify_saved_settings(settings_client, change):
    settings_client.put("/api/settings", json={"user_id": 42, **CUSTOM})
    response = settings_client.put("/api/settings", json={"user_id": 42, **change})
    assert response.status_code == 400
    assert settings_client.get("/api/settings?user_id=42").get_json() == {"user_id": 42, **CUSTOM}


def test_database_failure_is_reported_without_claiming_success(settings_client, monkeypatch):
    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    for response in (
        settings_client.get("/api/settings?user_id=42"),
        settings_client.put("/api/settings", json={"user_id": 42, **CUSTOM}),
        settings_client.post("/api/settings/reset", json={"user_id": 42}),
    ):
        assert response.status_code >= 500
        assert response.is_json
        assert response.get_json().get("error")
