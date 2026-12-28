"""Lớp GameEngine: xử lý toàn bộ luật chơi cho 1 phiên game rắn săn mồi."""

import random
import time
from threading import Lock
from typing import Any

from core.board import Board
from core.constants import (
    DIFFICULTY_TICK_MS,
    DeathReason,
    Difficulty,
    GameEvent,
    GameMode,
    GameStatus,
    NORMAL_FOOD_SCORE,
    VALID_GRID_SIZES,
    sanitize_player_name,
)
from core.snake import Snake


class GameEngine:
    """Quản lý trạng thái, vòng đời và tính điểm cho một phiên chơi độc lập."""

    def __init__(
        self,
        session_id: str,
        player_name: str | None = None,
        user_id: int | None = None,
        mode: str = GameMode.CLASSIC.value,
        difficulty: str = Difficulty.MEDIUM.value,
        grid_size: int = 20,
        obstacles: list[list[int]] | None = None,
        high_score: int = 0,
        rng: random.Random | None = None,
    ) -> None:
        self.update_lock = Lock()
        self.session_id: str = session_id
        self.user_id: int | None = int(user_id) if user_id is not None else None
        self.player_name: str = sanitize_player_name(player_name)
        self.mode: str = self._normalize_mode(mode)
        self.difficulty: str = self._normalize_difficulty(difficulty)
        self.grid_size: int = grid_size if grid_size in VALID_GRID_SIZES else 20
        self.tick_ms: int = DIFFICULTY_TICK_MS[self.difficulty]
        self.high_score: int = max(0, int(high_score))

        active_obstacles = (
            obstacles if self.mode == GameMode.OBSTACLE.value else []
        )
        self.board: Board = Board(
            grid_size=self.grid_size,
            obstacles=active_obstacles,
            rng=rng,
        )
        # Đặt rắn ở hàng y=3 phía trên-trái (thoáng, không chạm vật cản ở giữa sân)
        self.snake: Snake = Snake(start_head=(5, 3))
        self.board.spawn_food(self.snake.occupied_set())

        self.status: str = GameStatus.READY.value
        self.score: int = 0
        self.death_reason: str | None = None
        self.score_result: dict[str, Any] | None = None

        now = time.monotonic()
        self.last_active: float = now
        self._play_segment_start: float | None = None
        self._accumulated_play_sec: float = 0.0

    @staticmethod
    def _normalize_mode(mode: str) -> str:
        upper = str(mode).upper()
        valid = {item.value for item in GameMode}
        if upper in valid:
            return upper
        return GameMode.CLASSIC.value

    @staticmethod
    def _normalize_difficulty(difficulty: str) -> str:
        upper = str(difficulty).upper()
        valid = {item.value for item in Difficulty}
        if upper in valid:
            return upper
        return Difficulty.MEDIUM.value

    def _touch(self) -> None:
        self.last_active = time.monotonic()

    def _start_timer(self) -> None:
        if self._play_segment_start is None:
            self._play_segment_start = time.monotonic()

    def _stop_timer(self) -> None:
        if self._play_segment_start is not None:
            self._accumulated_play_sec += (
                time.monotonic() - self._play_segment_start
            )
            self._play_segment_start = None

    @property
    def duration_sec(self) -> int:
        total = self._accumulated_play_sec
        if self._play_segment_start is not None:
            total += time.monotonic() - self._play_segment_start
        return max(0, int(total))

    def start(self) -> dict[str, Any]:
        """Chuyển phiên từ READY sang PLAYING."""
        self._touch()
        if self.status == GameStatus.READY.value:
            self.status = GameStatus.PLAYING.value
            self._start_timer()
        return self.to_state_dict(events=[])

    def queue_direction(self, direction: str) -> bool:
        """Nhận phím điều hướng từ người chơi.

        Nếu phiên đang ở READY, lần bấm phím đầu tiên sẽ tự chuyển sang PLAYING.
        """
        self._touch()
        if self.status == GameStatus.READY.value:
            self.status = GameStatus.PLAYING.value
            self._start_timer()
        if self.status != GameStatus.PLAYING.value:
            return False
        return self.snake.enqueue_direction(direction)

    def pause(self) -> dict[str, Any]:
        """Tạm dừng ván đang chạy (PLAYING -> PAUSED)."""
        self._touch()
        if self.status == GameStatus.PLAYING.value:
            self.status = GameStatus.PAUSED.value
            self._stop_timer()
        return {"session_id": self.session_id, "status": self.status}

    def resume(self) -> dict[str, Any]:
        """Tiếp tục ván đang tạm dừng (PAUSED -> PLAYING)."""
        self._touch()
        if self.status == GameStatus.PAUSED.value:
            self.status = GameStatus.PLAYING.value
            self._start_timer()
        return {"session_id": self.session_id, "status": self.status}

    def tick(self) -> dict[str, Any]:
        """Tiến 1 bước di chuyển của rắn và trả về trạng thái JSON mới nhất."""
        self._touch()
        events: list[str] = []

        if self.status != GameStatus.PLAYING.value:
            return self.to_state_dict(events=events)

        direction = self.snake.consume_next_direction()
        next_head = self.snake.peek_next_head(direction)

        # 1. Kiểm tra biên bàn cờ
        if self.board.is_out_of_bounds(next_head):
            if self.mode == GameMode.WRAP.value:
                next_head = self.board.wrap_position(next_head)
            else:
                return self._finish_game(DeathReason.HIT_WALL.value)

        # 2. Kiểm tra va chạm chướng ngại vật (chế độ OBSTACLE)
        if self.board.is_obstacle(next_head):
            return self._finish_game(DeathReason.HIT_OBSTACLE.value)

        will_eat = self.board.food is not None and next_head == self.board.food

        # 3. Kiểm tra tự cắn thân (khi không ăn mồi thì ô đuôi sẽ rút đi nên không va chạm)
        if self.snake.occupies(next_head, include_tail=will_eat):
            return self._finish_game(DeathReason.HIT_SELF.value)

        # 4. Di chuyển rắn & xử lý ăn mồi
        self.snake.move(next_head, grow=will_eat)
        if will_eat:
            self.score += NORMAL_FOOD_SCORE
            if self.score > self.high_score:
                self.high_score = self.score
            events.append(GameEvent.ATE_FOOD.value)
            self.board.spawn_food(self.snake.occupied_set())

        return self.to_state_dict(events=events)

    def _finish_game(self, reason: str) -> dict[str, Any]:
        self.status = GameStatus.GAME_OVER.value
        self.death_reason = reason
        self._stop_timer()
        return self.to_state_dict(events=[GameEvent.GAME_OVER.value])

    def get_summary(self) -> dict[str, Any]:
        """Trả bản tóm tắt ván chơi đúng theo chữ ký hàm save_score(session_summary)."""
        return {
            "user_id": self.user_id,
            "player_name": self.player_name,
            "score": self.score,
            "snake_length": self.snake.length,
            "duration_sec": self.duration_sec,
            "mode": self.mode,
            "difficulty": self.difficulty,
        }

    def to_state_dict(self, events: list[str] | None = None) -> dict[str, Any]:
        """Xuất trạng thái JSON chuẩn cho API /api/game/start và /api/game/tick."""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "player_name": self.player_name,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "status": self.status,
            "score": self.score,
            "high_score": self.high_score,
            "length": self.snake.length,
            "duration_sec": self.duration_sec,
            "tick_ms": self.tick_ms,
            "grid_size": self.grid_size,
            "direction": self.snake.direction,
            "snake": self.snake.to_list(),
            "food": self.board.food_to_list(),
            "bonus_food": None,
            "obstacles": self.board.obstacles_to_list(),
            "events": events if events is not None else [],
            "death_reason": self.death_reason,
            "score_result": self.score_result,
        }
