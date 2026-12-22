"""Xử lý đọc/cập nhật bảng settings trong MySQL theo user_id (Trần Hòa phụ trách).

Các hằng số kiểm tra và hàm MySQL đã được import sẵn bên dưới — xem docs/DEV_GUIDE.md.
"""

from typing import Any

from core.constants import (
    DEFAULT_SETTINGS,
    DEFAULT_USER_ID,
    VALID_GRID_SIZES,
    VALID_THEMES,
)
from core.db import execute, query_one


def get_current_settings(user_id: int = DEFAULT_USER_ID) -> dict[str, Any]:
    """TODO (Trần Hòa): Dùng query_one() truy vấn bảng settings theo user_id.

    Nếu user_id chưa có dòng cấu hình riêng trong bảng settings, trả về DEFAULT_SETTINGS.
    """
    result = dict(DEFAULT_SETTINGS)
    result["user_id"] = int(user_id)
    return result
