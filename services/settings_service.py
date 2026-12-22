"""Xử lý đọc/cập nhật bảng settings trong MySQL theo user_id (Trần Hòa phụ trách).

Đặt tại tầng services/ dùng chung để tránh các feature gọi chéo nhau.
Các hằng số, hàm MySQL và entity UserSettings đã được import sẵn bên dưới.
"""

from typing import Any

from core.constants import (
    DEFAULT_SETTINGS,
    DEFAULT_USER_ID,
    VALID_GRID_SIZES,
    VALID_THEMES,
)
from core.db import execute, query_one
from core.models import UserSettings


def get_current_settings(user_id: int = DEFAULT_USER_ID) -> dict[str, Any]:
    """TODO (Trần Hòa): Dùng query_one() truy vấn bảng settings theo user_id.

    Nếu có dòng trong DB -> trả UserSettings.from_row(row).to_dict().
    Nếu chưa có -> trả UserSettings.default(user_id).to_dict().
    """
    return UserSettings.default(user_id=user_id).to_dict()
