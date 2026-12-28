"""API JSON cho cài đặt trò chơi."""

from flask import Blueprint, current_app, jsonify, request

from core.constants import DEFAULT_USER_ID, VALID_GRID_SIZES, VALID_THEMES
from services.settings_service import get_current_settings, reset_settings, save_settings

settings_api_bp = Blueprint("settings_api", __name__)
SETTING_FIELDS = frozenset({"theme", "grid_size", "show_grid", "sound_on"})


def _user_id(value):
    if isinstance(value, bool):
        raise ValueError("user_id không hợp lệ.")
    if isinstance(value, str):
        if not value.isascii() or not value.isdigit() or len(value) > 10:
            raise ValueError("user_id không hợp lệ.")
        value = int(value)
    if not isinstance(value, int) or not 1 <= value <= 2147483647:
        raise ValueError("user_id không hợp lệ.")
    return value


def _validate_changes(data):
    if set(data) - SETTING_FIELDS - {"user_id"}:
        raise ValueError("Có trường cài đặt không hợp lệ.")
    changes = {key: data[key] for key in SETTING_FIELDS if key in data}
    if not changes:
        raise ValueError("Thiếu dữ liệu cài đặt.")
    if "theme" in changes and changes["theme"] not in VALID_THEMES:
        raise ValueError("Theme phải là light hoặc dark.")
    if "grid_size" in changes and (
        type(changes["grid_size"]) is not int or changes["grid_size"] not in VALID_GRID_SIZES
    ):
        raise ValueError("Kích thước lưới phải là 15, 20 hoặc 25.")
    for key in ("show_grid", "sound_on"):
        if key in changes and not isinstance(changes[key], bool):
            raise ValueError(f"{key} phải là giá trị boolean.")
    return changes


def _request_user_id(data=None):
    if data is not None and "user_id" in data:
        return _user_id(data["user_id"])
    return _user_id(request.args.get("user_id", DEFAULT_USER_ID))


def _run(operation, wrap=False):
    try:
        result = operation()
        return jsonify({"ok": True, "settings": result} if wrap else result)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        current_app.logger.exception("Không thể xử lý cài đặt")
        return jsonify({"error": "Không thể xử lý cài đặt lúc này."}), 500


@settings_api_bp.get("/settings")
def get_settings():
    return _run(lambda: get_current_settings(_request_user_id()))


@settings_api_bp.put("/settings")
def update_settings():
    def update():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Dữ liệu JSON không hợp lệ.")
        user_id = _request_user_id(data)
        return save_settings(user_id, _validate_changes(data))

    return _run(update, wrap=True)


@settings_api_bp.post("/settings/reset")
def restore_settings():
    def reset():
        data = request.get_json(silent=True)
        if data is None and request.get_data():
            raise ValueError("Dữ liệu JSON không hợp lệ.")
        if data is not None and (not isinstance(data, dict) or set(data) - {"user_id"}):
            raise ValueError("Dữ liệu đặt lại không hợp lệ.")
        return reset_settings(_request_user_id(data))

    return _run(reset)
