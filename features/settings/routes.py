"""Blueprint Cài đặt & Luật chơi (Trần Hòa phụ trách).

Hiện tại chỉ trả dữ liệu giả (mock) để web chạy lên được ngay.
Chỉ import từ core/* và services/* — tuyệt đối không import chéo sang features/*.
"""

from flask import Blueprint, jsonify, render_template, request

from core.constants import DEFAULT_USER_ID, VALID_GRID_SIZES, VALID_THEMES
from core.db import execute, query_one
from core.models import UserSettings
from services.settings_service import get_current_settings

settings_bp = Blueprint("settings", __name__)


@settings_bp.get("/settings")
def settings_page():
    """Hiển thị Màn hình 5 — Cài đặt & Luật chơi."""
    return render_template("settings.html")


@settings_bp.get("/api/settings")
def get_settings():
    """TODO (Trần Hòa):
    - Đọc user_id từ request.args.get("user_id", default=DEFAULT_USER_ID, type=int)
      rồi gọi get_current_settings(user_id) trong services/settings_service.py.
    - Bổ sung thêm 2 route: PUT /api/settings và POST /api/settings/reset.
    """
    return jsonify(get_current_settings())
