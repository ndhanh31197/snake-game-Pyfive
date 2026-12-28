"""Đọc và lưu cấu hình trò chơi theo người dùng."""

from typing import Any

from core.constants import DEFAULT_USER_ID
from core.db import execute, query_one
from core.models import UserSettings


def get_current_settings(user_id: int = DEFAULT_USER_ID) -> dict[str, Any]:
    row = query_one("SELECT * FROM settings WHERE user_id = %s", (user_id,))
    settings = UserSettings.from_row(row) if row else UserSettings.default(user_id)
    return settings.to_dict()


def save_settings(user_id: int, changes: dict[str, Any]) -> dict[str, Any]:
    """Lưu cấu hình đã được API kiểm tra, giữ các trường không được gửi."""
    current = get_current_settings(user_id)
    current.update(changes)
    current["user_id"] = user_id
    return _write_settings(UserSettings.from_row(current))


def _write_settings(settings: UserSettings) -> dict[str, Any]:
    execute(
        "INSERT INTO settings (user_id, theme, grid_size, show_grid, sound_on) "
        "VALUES (%s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE "
        "theme=VALUES(theme), grid_size=VALUES(grid_size), "
        "show_grid=VALUES(show_grid), sound_on=VALUES(sound_on)",
        settings.to_upsert_params(),
    )
    return settings.to_dict()


def reset_settings(user_id: int) -> dict[str, Any]:
    return _write_settings(UserSettings.default(user_id))
