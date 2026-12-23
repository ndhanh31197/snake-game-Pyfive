"""REST API Cài đặt trò chơi — Trần Hòa.

Gắn dưới tiền tố /api:
- GET  /api/settings
- PUT  /api/settings
- POST /api/settings/reset

Hiện tại chỉ trả dữ liệu giả (mock). Chỉ import từ core/* và services/*.
"""

from flask import Blueprint, jsonify, request

from core.constants import DEFAULT_USER_ID, VALID_GRID_SIZES, VALID_THEMES
from core.db import execute, query_one
from core.models import UserSettings
from services.settings_service import get_current_settings

settings_api_bp = Blueprint("settings_api", __name__)


@settings_api_bp.get("/settings")
def get_settings():
    """TODO (Trần Hòa):
    - Đọc user_id từ request.args.get("user_id", default=DEFAULT_USER_ID, type=int)
      rồi gọi get_current_settings(user_id) trong services/settings_service.py.
    - Bổ sung thêm 2 route: PUT /settings và POST /settings/reset.
    """
    return jsonify(get_current_settings())
