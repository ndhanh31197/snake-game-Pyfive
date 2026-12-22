"""Xử lý lưu và truy vấn bảng xếp hạng từ bảng highscores (Đức Hạnh phụ trách).

Đặt tại tầng services/ dùng chung để tránh các feature gọi chéo nhau.
Các hàm MySQL và entity HighScore đã được import sẵn bên dưới.
"""

from typing import Any

from core.db import execute, query_all, query_one
from core.models import HighScore


def save_score(session_summary: dict[str, Any]) -> dict[str, Any]:
    """Hợp đồng hàm chung để lưu điểm khi ván chơi kết thúc (GAME_OVER).

    Tham số session_summary gồm:
        user_id, player_name, score, snake_length, duration_sec, mode, difficulty

    TODO (Đức Hạnh):
        1. Tạo HighScore.from_row(session_summary) rồi dùng execute() INSERT vào bảng highscores.
        2. Dùng query_one() để tính thứ hạng (rank) và kiểm tra is_new_record.
        3. Trả về {"id": ..., "rank": ..., "is_new_record": ...}.
    """
    return {
        "id": None,
        "rank": None,
        "is_new_record": False,
        "mock": True,
    }
