"""Blueprint Cài đặt & Luật chơi (Trần Hòa phụ trách).

Hiện tại chỉ trả dữ liệu giả (mock) để web chạy lên được ngay.
Các hàm & hằng số cần dùng đã được import sẵn bên dưới — xem docs/DEV_GUIDE.md.
"""

from flask import Blueprint, jsonify, render_template, request

from core.constants import DEFAULT_USER_ID, VALID_GRID_SIZES, VALID_THEMES
from core.db import execute, query_one
from features.settings.settings_service import get_current_settings

settings_bp = Blueprint("settings", __name__)


@settings_bp.get("/settings")
def settings_page():
    """Hiển thị Màn hình 5 — Cài đặt & Luật chơi."""
    return render_template("settings.html")


@settings_bp.get("/api/settings")
def get_settings():
    """TODO (Trần Hòa):
    - Đọc user_id từ request.args.get("user_id", default=DEFAULT_USER_ID, type=int)
      rồi gọi get_current_settings(user_id).
    - Bổ sung thêm 2 route: PUT /api/settings và POST /api/settings/reset.
    """
    return jsonify(get_current_settings())
