"""Xử lý lưu và truy vấn bảng xếp hạng từ bảng highscores (Đức Hạnh phụ trách).

Các hàm thao tác MySQL đã được import sẵn bên dưới — xem mẫu SQL trong docs/DEV_GUIDE.md.
"""

from typing import Any

from core.db import execute, query_all, query_one


def save_score(session_summary: dict[str, Any]) -> dict[str, Any]:
    """Hợp đồng hàm chung để lưu điểm khi ván chơi kết thúc (GAME_OVER).

    Tham số session_summary gồm:
        user_id, player_name, score, snake_length, duration_sec, mode, difficulty

    TODO (Đức Hạnh):
        1. Dùng execute() để INSERT vào bảng highscores (lưu kèm user_id).
        2. Dùng query_one() để tính thứ hạng (rank) và kiểm tra is_new_record.
        3. Trả về {"id": ..., "rank": ..., "is_new_record": ...}.
    """
    return {
        "id": None,
        "rank": None,
        "is_new_record": False,
        "mock": True,
    }
