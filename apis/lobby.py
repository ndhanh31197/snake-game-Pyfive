"""REST API Trang chủ / Sảnh chờ (Home Lobby) — Hồng Hạnh.

Gắn dưới tiền tố /api:
- POST /api/users : tìm hoặc tạo người chơi qua services.user_service.
- GET  /api/maps  : lấy danh sách bản đồ từ MySQL qua core.db và core.models.GameMap.
"""

from flask import Blueprint, current_app, jsonify, request

from core.db import query_all
from core.models import GameMap, User
from services.user_service import get_or_create_user

lobby_api_bp = Blueprint("lobby_api", __name__)


@lobby_api_bp.post("/users")
def create_or_get_user():
    """Tìm hoặc tạo người chơi theo username.

    Request JSON:  {"username": "Hồng Hạnh"}
    Response JSON: {"id": 2, "username": "Hồng Hạnh"}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    username = payload.get("username")
    if username is None or not str(username).strip():
        return jsonify({"error": "Thiếu tên người chơi."}), 400

    try:
        user = User.from_row(get_or_create_user(str(username)))
        return jsonify(user.to_dict()), 200
    except Exception:
        current_app.logger.exception("Unable to find or create Snake Pyfive user")
        return jsonify({"error": "Không thể lưu thông tin người chơi. Vui lòng thử lại."}), 500


@lobby_api_bp.get("/maps")
def get_maps():
    """Trả metadata bản đồ vật cản; không gửi obstacles_json về trình duyệt."""
    try:
        rows = query_all(
            "SELECT id, name, grid_size FROM maps ORDER BY id ASC"
        )
        maps = [
            GameMap.from_row(row).to_dict(include_obstacles=False)
            for row in rows
        ]
        return jsonify({"maps": maps}), 200
    except Exception:
        current_app.logger.exception("Unable to load Snake Pyfive maps")
        return jsonify({"error": "Không thể tải danh sách bản đồ."}), 500
