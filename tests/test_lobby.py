"""Unit tests for Hồng Hạnh's Home Lobby (pages/lobby + apis/lobby).

Run from the repository root:
    pytest tests/test_lobby.py -v
"""

from pathlib import Path
import shutil

import pytest
from flask import Blueprint, Flask

from apis import lobby as lobby_api
from pages.lobby import routes as lobby_pages


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def client(tmp_path):
    """Use a minimal base.html in pages/ layout with lobby/home.html."""
    pages_dir = tmp_path / "pages"
    lobby_dir = pages_dir / "lobby"
    lobby_dir.mkdir(parents=True)
    (pages_dir / "base.html").write_text(
        "<!doctype html><html><head>"
        "{% block title %}{% endblock %}"
        "{% block extra_css %}{% endblock %}"
        "</head><body>"
        "{% block content %}{% endblock %}"
        "{% block extra_js %}{% endblock %}"
        "</body></html>",
        encoding="utf-8",
    )
    shutil.copy(
        PROJECT_ROOT / "pages" / "lobby" / "home.html",
        lobby_dir / "home.html",
    )

    app = Flask(__name__, template_folder=str(pages_dir))
    app.config.update(TESTING=True)
    app.register_blueprint(lobby_pages.lobby_page_bp)

    api_bp = Blueprint("api_test", __name__, url_prefix="/api")
    api_bp.register_blueprint(lobby_api.lobby_api_bp)
    app.register_blueprint(api_bp)

    with app.test_client() as test_client:
        yield test_client


def test_home_route_renders_lobby_and_loads_owned_assets(client):
    response = client.get("/")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Thiết lập ván chơi mới" in html
    assert "Cổ điển" in html
    assert "Top 5 điểm cao" in html
    assert "BẮT ĐẦU CHƠI" in html
    assert "lobby/home.css" in html
    assert "lobby/home.js" in html


def test_create_user_returns_core_user(client, monkeypatch):
    called = {}

    def fake_get_or_create_user(username):
        called["username"] = username
        return {"id": 7, "username": "Hong Hanh"}

    monkeypatch.setattr(lobby_api, "get_or_create_user", fake_get_or_create_user)

    response = client.post("/api/users", json={"username": "Hong Hanh"})

    assert response.status_code == 200
    assert response.get_json() == {"id": 7, "username": "Hong Hanh"}
    assert called["username"] == "Hong Hanh"


def test_create_user_rejects_missing_or_blank_username(client, monkeypatch):
    def should_not_be_called(_username):
        raise AssertionError("User service must not run for a blank username")

    monkeypatch.setattr(lobby_api, "get_or_create_user", should_not_be_called)

    missing = client.post("/api/users", json={})
    blank = client.post("/api/users", json={"username": "   "})

    assert missing.status_code == 400
    assert blank.status_code == 400
    assert missing.get_json() == {"error": "Thiếu tên người chơi."}


def test_create_user_returns_controlled_error_when_core_fails(client, monkeypatch):
    def fail_to_create(_username):
        raise RuntimeError("Database is unavailable")

    monkeypatch.setattr(lobby_api, "get_or_create_user", fail_to_create)

    response = client.post("/api/users", json={"username": "Hồng Hạnh"})

    assert response.status_code == 500
    assert "error" in response.get_json()


def test_maps_api_returns_required_fields_in_query_order(client, monkeypatch):
    fake_maps = [
        {"id": "cross_center", "name": "Chữ thập giữa sân", "grid_size": 20},
        {"id": "four_pillars", "name": "Bốn trụ góc", "grid_size": 20},
    ]
    called = {}

    def fake_query_all(sql, params=()):
        called["sql"] = sql
        called["params"] = params
        return fake_maps

    monkeypatch.setattr(lobby_api, "query_all", fake_query_all)

    response = client.get("/api/maps")

    assert response.status_code == 200
    assert response.get_json() == {"maps": fake_maps}
    assert called["sql"] == "SELECT id, name, grid_size FROM maps ORDER BY id ASC"
    assert called["params"] == ()


def test_maps_api_returns_empty_array_when_database_has_no_maps(client, monkeypatch):
    monkeypatch.setattr(lobby_api, "query_all", lambda _sql, params=(): [])

    response = client.get("/api/maps")

    assert response.status_code == 200
    assert response.get_json() == {"maps": []}


def test_maps_api_reports_database_error(client, monkeypatch):
    def fail_to_load(_sql, params=()):
        raise RuntimeError("Database is unavailable")

    monkeypatch.setattr(lobby_api, "query_all", fail_to_load)

    response = client.get("/api/maps")

    assert response.status_code == 500
    assert response.get_json() == {"error": "Không thể tải danh sách bản đồ."}
