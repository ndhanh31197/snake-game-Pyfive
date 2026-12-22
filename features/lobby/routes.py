"""Blueprint Trang chủ, hồ sơ người chơi nhanh & danh sách bản đồ (Hồng Hạnh phụ trách).

Hiện tại chỉ trả dữ liệu giả (mock) để web chạy lên được ngay.
Các hàm core cần dùng đã được import sẵn bên dưới — xem hướng dẫn trong docs/DEV_GUIDE.md.
"""

from flask import Blueprint, jsonify, render_template, request

from core.db import query_all
from core.user_service import get_or_create_user

lobby_bp = Blueprint("lobby", __name__)


@lobby_bp.get("/")
def home_page():
    """Hiển thị Màn hình 1 — Trang chủ / Sảnh chọn chế độ."""
    return render_template("home.html")


@lobby_bp.post("/api/users")
def enter_user():
    """TODO (Hồng Hạnh):
    1. Lấy payload JSON: payload = request.get_json(silent=True) or {}
    2. Gọi user = get_or_create_user(payload.get("username"))
    3. Trả jsonify(user) -> {"id": ..., "username": ...}
    """
    return jsonify({"id": 1, "username": "Player1", "mock": True})


@lobby_bp.get("/api/maps")
def get_maps():
    """TODO (Hồng Hạnh):
    1. Gọi rows = query_all("SELECT id, name, grid_size FROM maps ORDER BY id ASC")
    2. Trả jsonify({"maps": rows})
    """
    mock_maps = [
        {"id": "cross_center", "name": "Chữ thập giữa sân (mock)", "grid_size": 20},
    ]
    return jsonify({"maps": mock_maps, "mock": True})
