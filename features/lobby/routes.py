"""Blueprint Trang chủ / Sảnh chờ (Home Lobby) — Hồng Hạnh.

Phạm vi đúng theo docs/DEV_GUIDE.md:
- GET  /            : hiển thị trang chủ.
- POST /api/users   : tìm hoặc tạo người chơi qua Core user_service.
- GET  /api/maps    : lấy danh sách bản đồ từ MySQL qua Core db.

Các API điểm số, cài đặt và gameplay thuộc các thành viên khác.
"""

from flask import Blueprint, current_app, jsonify, render_template, request

from core.db import query_all
from core.user_service import get_or_create_user

lobby_bp = Blueprint("lobby", __name__)


@lobby_bp.get("/")
def home_page():
    """Hiển thị Màn hình 1 — Trang chủ / Sảnh chọn chế độ."""
    return render_template("home.html")


@lobby_bp.post("/api/users")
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
        user = get_or_create_user(str(username))
        return jsonify({"id": int(user["id"]), "username": str(user["username"])}), 200
    except Exception:
        current_app.logger.exception("Unable to find or create Snake Pyfive user")
        return jsonify({"error": "Không thể lưu thông tin người chơi. Vui lòng thử lại."}), 500


@lobby_bp.get("/api/maps")
def get_maps():
    """Trả metadata bản đồ vật cản; không gửi obstacles_json về trình duyệt."""
    try:
        rows = query_all(
            "SELECT id, name, grid_size FROM maps ORDER BY id ASC"
        )
        maps = [
            {
                "id": str(row["id"]),
                "name": str(row["name"]),
                "grid_size": int(row["grid_size"]),
            }
            for row in rows
        ]
        return jsonify({"maps": maps}), 200
    except Exception:
        current_app.logger.exception("Unable to load Snake Pyfive maps")
        return jsonify({"error": "Không thể tải danh sách bản đồ."}), 500
