"""Các lớp Entity (@dataclass) ánh xạ 4 bảng MySQL trong snake_pyfive (Core — Đình Đức).

Ưu điểm khi dùng các model này thay cho dict rời rạc:
- Có gợi ý tên trường (autocomplete) và kiểm tra kiểu rõ ràng.
- Tự động chuẩn hóa dữ liệu từ MySQL:
  + TINYINT(1) (0/1) -> bool chuẩn Python (show_grid, sound_on)
  + DATETIME -> chuỗi "YYYY-MM-DD HH:MM:SS" sẵn sàng trả jsonify()
  + JSON (obstacles_json) -> list[list[int]] tự động parse
- Tương thích ngược 100% với JSON API hiện tại qua .to_dict().
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
import json
from typing import Any

from core.constants import DEFAULT_SETTINGS, DEFAULT_USER_ID


def _format_datetime(value: Any) -> str | None:
    """Chuyển datetime từ MySQL sang chuỗi ISO đơn giản để jsonify() không bị lỗi."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def _parse_obstacles(raw: Any) -> list[list[int]]:
    """Chuyển cột obstacles_json (str/bytes/list/None) về list[[x, y], ...]."""
    if raw is None:
        return []
    parsed = raw
    if isinstance(raw, (bytes, bytearray)):
        parsed = json.loads(raw.decode("utf-8"))
    elif isinstance(raw, str):
        parsed = json.loads(raw)
    if not isinstance(parsed, list):
        return []
    return [[int(cell[0]), int(cell[1])] for cell in parsed]


@dataclass
class User:
    """Ánh xạ bảng `users` (hồ sơ người chơi nhanh, không dùng mật khẩu)."""

    id: int
    username: str
    created_at: str | None = None

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "User":
        return cls(
            id=int(row["id"]),
            username=str(row["username"]),
            created_at=_format_datetime(row.get("created_at")),
        )

    def to_dict(self, include_created_at: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "username": self.username,
        }
        if include_created_at and self.created_at is not None:
            data["created_at"] = self.created_at
        return data


@dataclass
class HighScore:
    """Ánh xạ bảng `highscores` (kết quả ván chơi & bảng xếp hạng)."""

    player_name: str
    score: int
    snake_length: int
    duration_sec: int
    mode: str
    difficulty: str
    user_id: int | None = None
    id: int | None = None
    played_at: str | None = None

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "HighScore":
        raw_uid = row.get("user_id")
        raw_id = row.get("id")
        return cls(
            id=int(raw_id) if raw_id is not None else None,
            user_id=int(raw_uid) if raw_uid is not None else None,
            player_name=str(row["player_name"]),
            score=int(row["score"]),
            snake_length=int(row["snake_length"]),
            duration_sec=int(row["duration_sec"]),
            mode=str(row["mode"]),
            difficulty=str(row["difficulty"]),
            played_at=_format_datetime(row.get("played_at")),
        )

    def to_insert_params(self) -> tuple[Any, ...]:
        """Trả tuple 7 tham số đúng thứ tự câu INSERT vào bảng highscores."""
        return (
            self.user_id,
            self.player_name,
            self.score,
            self.snake_length,
            self.duration_sec,
            self.mode,
            self.difficulty,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "player_name": self.player_name,
            "score": self.score,
            "snake_length": self.snake_length,
            "duration_sec": self.duration_sec,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "played_at": self.played_at,
        }


@dataclass
class UserSettings:
    """Ánh xạ bảng `settings` (cấu hình hiển thị & âm thanh theo từng user_id)."""

    user_id: int = DEFAULT_USER_ID
    theme: str = str(DEFAULT_SETTINGS["theme"])
    grid_size: int = int(DEFAULT_SETTINGS["grid_size"])
    show_grid: bool = bool(DEFAULT_SETTINGS["show_grid"])
    sound_on: bool = bool(DEFAULT_SETTINGS["sound_on"])
    id: int | None = None
    updated_at: str | None = None

    @classmethod
    def default(cls, user_id: int = DEFAULT_USER_ID) -> "UserSettings":
        return cls(user_id=int(user_id))

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "UserSettings":
        raw_id = row.get("id")
        return cls(
            id=int(raw_id) if raw_id is not None else None,
            user_id=int(row.get("user_id", DEFAULT_USER_ID)),
            theme=str(row.get("theme", DEFAULT_SETTINGS["theme"])),
            grid_size=int(row.get("grid_size", DEFAULT_SETTINGS["grid_size"])),
            show_grid=bool(row.get("show_grid", DEFAULT_SETTINGS["show_grid"])),
            sound_on=bool(row.get("sound_on", DEFAULT_SETTINGS["sound_on"])),
            updated_at=_format_datetime(row.get("updated_at")),
        )

    def to_upsert_params(self) -> tuple[Any, ...]:
        """Trả tuple 5 tham số cho câu INSERT ... ON DUPLICATE KEY UPDATE."""
        return (
            self.user_id,
            self.theme,
            self.grid_size,
            self.show_grid,
            self.sound_on,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "theme": self.theme,
            "grid_size": self.grid_size,
            "show_grid": self.show_grid,
            "sound_on": self.sound_on,
        }


@dataclass
class GameMap:
    """Ánh xạ bảng `maps` (bản đồ chướng ngại vật chế độ OBSTACLE)."""

    id: str
    name: str
    grid_size: int = 20
    obstacles: list[list[int]] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "GameMap":
        raw_obstacles = row.get("obstacles_json")
        if raw_obstacles is None and "obstacles" in row:
            raw_obstacles = row.get("obstacles")
        return cls(
            id=str(row["id"]),
            name=str(row["name"]),
            grid_size=int(row.get("grid_size", 20)),
            obstacles=_parse_obstacles(raw_obstacles),
        )

    def to_dict(self, include_obstacles: bool = True) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "grid_size": self.grid_size,
        }
        if include_obstacles:
            data["obstacles"] = self.obstacles
        return data
