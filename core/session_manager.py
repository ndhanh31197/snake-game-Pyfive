"""Quản lý các phiên chơi đang hoạt động trong RAM (có tự động dọn phiên cũ)."""

import threading
import time
import uuid

from core.constants import Difficulty, GameMode, SESSION_TTL_SECONDS
from core.game_engine import GameEngine


class SessionManager:
    """Lưu trữ dict[session_id, GameEngine] an toàn đa luồng trong tiến trình Flask."""

    def __init__(self, ttl_seconds: int = SESSION_TTL_SECONDS) -> None:
        self._ttl_seconds: int = ttl_seconds
        self._sessions: dict[str, GameEngine] = {}
        self._lock: threading.Lock = threading.Lock()

    def create_session(
        self,
        player_name: str | None = None,
        user_id: int | None = None,
        mode: str = GameMode.CLASSIC.value,
        difficulty: str = Difficulty.MEDIUM.value,
        grid_size: int = 20,
        obstacles: list[list[int]] | None = None,
        high_score: int = 0,
    ) -> GameEngine:
        """Tạo phiên chơi mới và tự dọn các phiên đã quá thời gian chờ."""
        with self._lock:
            self._cleanup_expired_unlocked()
            session_id = uuid.uuid4().hex[:8]
            engine = GameEngine(
                session_id=session_id,
                player_name=player_name,
                user_id=user_id,
                mode=mode,
                difficulty=difficulty,
                grid_size=grid_size,
                obstacles=obstacles,
                high_score=high_score,
            )
            self._sessions[session_id] = engine
            return engine

    def get_session(self, session_id: str) -> GameEngine | None:
        with self._lock:
            return self._sessions.get(session_id)

    def delete_session(self, session_id: str) -> bool:
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                return True
            return False

    def cleanup_expired(self) -> int:
        with self._lock:
            return self._cleanup_expired_unlocked()

    def _cleanup_expired_unlocked(self) -> int:
        now = time.monotonic()
        expired_ids = [
            sid
            for sid, engine in self._sessions.items()
            if (now - engine.last_active) > self._ttl_seconds
        ]
        for sid in expired_ids:
            del self._sessions[sid]
        return len(expired_ids)

    @property
    def active_count(self) -> int:
        with self._lock:
            return len(self._sessions)


# Singleton dùng chung giữa các Blueprint
session_manager = SessionManager()
