"""Tiện ích quản lý hồ sơ người chơi nhanh trong bảng users (Core — Đình Đức).

Không dùng mật khẩu: người chơi nhập tên là tự tìm hoặc tạo mới 1 dòng trong bảng users,
giúp gán user_id cho highscores và settings mà vẫn giữ trải nghiệm gõ tên là chơi ngay.
"""

from typing import Any

from core.constants import sanitize_player_name
from core.db import execute, query_one
from core.models import User


def get_or_create_user(raw_username: str | None) -> dict[str, Any]:
    """Tìm người chơi theo tên; nếu chưa có thì tự tạo mới trong bảng users.

    Trả về dict gồm: {"id": int, "username": str}.
    """
    username = sanitize_player_name(raw_username)
    existing = query_one(
        "SELECT id, username FROM users WHERE username = %s",
        (username,),
    )
    if existing is not None:
        return User.from_row(existing).to_dict()

    execute("INSERT IGNORE INTO users (username) VALUES (%s)", (username,))
    created = query_one(
        "SELECT id, username FROM users WHERE username = %s",
        (username,),
    )
    if created is None:
        raise RuntimeError(f"Không thể tạo hoặc truy vấn người chơi '{username}'.")
    return User.from_row(created).to_dict()


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    """Lấy thông tin người chơi theo id, trả None nếu không tồn tại."""
    row = query_one(
        "SELECT id, username, created_at FROM users WHERE id = %s",
        (int(user_id),),
    )
    if row is None:
        return None
    return User.from_row(row).to_dict(include_created_at=True)
