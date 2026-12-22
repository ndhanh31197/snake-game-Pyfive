"""Các hằng số, quy ước dùng chung giữa Core và 4 tính năng."""

from enum import Enum


class Direction(str, Enum):
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class GameMode(str, Enum):
    CLASSIC = "CLASSIC"
    WRAP = "WRAP"
    OBSTACLE = "OBSTACLE"


class Difficulty(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class GameStatus(str, Enum):
    READY = "READY"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    GAME_OVER = "GAME_OVER"


class DeathReason(str, Enum):
    HIT_WALL = "HIT_WALL"
    HIT_SELF = "HIT_SELF"
    HIT_OBSTACLE = "HIT_OBSTACLE"


class GameEvent(str, Enum):
    ATE_FOOD = "ATE_FOOD"
    GAME_OVER = "GAME_OVER"


DIRECTION_VECTORS: dict[str, tuple[int, int]] = {
    Direction.UP.value: (0, -1),
    Direction.DOWN.value: (0, 1),
    Direction.LEFT.value: (-1, 0),
    Direction.RIGHT.value: (1, 0),
}

OPPOSITE_DIRECTIONS: dict[str, str] = {
    Direction.UP.value: Direction.DOWN.value,
    Direction.DOWN.value: Direction.UP.value,
    Direction.LEFT.value: Direction.RIGHT.value,
    Direction.RIGHT.value: Direction.LEFT.value,
}

DIFFICULTY_TICK_MS: dict[str, int] = {
    Difficulty.EASY.value: 160,
    Difficulty.MEDIUM.value: 115,
    Difficulty.HARD.value: 80,
}

VALID_GRID_SIZES: tuple[int, ...] = (15, 20, 25)
VALID_THEMES: tuple[str, ...] = ("light", "dark")

DEFAULT_SETTINGS: dict = {
    "theme": "light",
    "grid_size": 20,
    "show_grid": True,
    "sound_on": True,
}

DEFAULT_USER_ID = 1
DEFAULT_PLAYER_NAME = "Player1"
MAX_PLAYER_NAME_LENGTH = 20

NORMAL_FOOD_SCORE = 10
INITIAL_SNAKE_LENGTH = 3
MAX_INPUT_QUEUE_SIZE = 2
SESSION_TTL_SECONDS = 30 * 60


def sanitize_player_name(raw_name: str | None) -> str:
    """Làm sạch tên người chơi: cắt khoảng trắng, tối đa 20 ký tự, trống -> Player1."""
    if raw_name is None:
        return DEFAULT_PLAYER_NAME
    cleaned = " ".join(str(raw_name).strip().split())
    if not cleaned:
        return DEFAULT_PLAYER_NAME
    return cleaned[:MAX_PLAYER_NAME_LENGTH]
