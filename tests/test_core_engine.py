"""Kiểm thử tự động cho toàn bộ phần Lõi chung (Core — Đình Đức).

Chạy được bằng cả `pytest` lẫn `python -m unittest tests/test_core_engine.py`
và không cần kết nối MySQL khi chạy.
"""

import random
import time
import unittest
from unittest.mock import patch

from core.constants import (
    DEFAULT_PLAYER_NAME,
    DeathReason,
    Difficulty,
    Direction,
    GameEvent,
    GameMode,
    GameStatus,
    NORMAL_FOOD_SCORE,
    sanitize_player_name,
)
from core.game_engine import GameEngine
from core.session_manager import SessionManager
from services.user_service import get_or_create_user


class TestCoreEngine(unittest.TestCase):
    def test_sanitize_player_name(self) -> None:
        self.assertEqual(sanitize_player_name(None), DEFAULT_PLAYER_NAME)
        self.assertEqual(sanitize_player_name("   "), DEFAULT_PLAYER_NAME)
        self.assertEqual(sanitize_player_name("  Trần   Hòa  "), "Trần Hòa")
        long_name = "A" * 35
        self.assertEqual(len(sanitize_player_name(long_name)), 20)

    def test_initial_state_and_normal_move(self) -> None:
        engine = GameEngine(
            session_id="s1",
            player_name="Đình Đức",
            mode=GameMode.CLASSIC.value,
            difficulty=Difficulty.MEDIUM.value,
            grid_size=20,
            rng=random.Random(42),
        )
        self.assertEqual(engine.status, GameStatus.READY.value)
        self.assertEqual(engine.snake.head, (5, 3))
        self.assertEqual(engine.snake.length, 3)

        engine.start()
        self.assertEqual(engine.status, GameStatus.PLAYING.value)

        # Đặt mồi ở xa để đảm bảo bước đi bình thường không ăn mồi
        engine.board.food = (15, 15)
        state = engine.tick()

        self.assertEqual(state["status"], GameStatus.PLAYING.value)
        self.assertEqual(state["snake"][0], [6, 3])
        self.assertEqual(state["length"], 3)
        self.assertEqual(state["score"], 0)

    def test_ignore_direct_180_reversal(self) -> None:
        engine = GameEngine(session_id="s2", rng=random.Random(1))
        engine.start()
        engine.board.food = (15, 15)

        accepted = engine.queue_direction(Direction.LEFT.value)
        self.assertFalse(accepted)

        state = engine.tick()
        self.assertEqual(state["direction"], Direction.RIGHT.value)
        self.assertEqual(state["snake"][0], [6, 3])

    def test_rapid_double_key_input_queue_prevents_self_collision(self) -> None:
        """Bấm nhanh DOWN rồi LEFT trong cùng 1 nhịp phải rẽ 2 bước hợp lệ, không tự cắn cổ."""
        engine = GameEngine(session_id="s3", rng=random.Random(2))
        engine.start()
        engine.board.food = (15, 15)

        self.assertTrue(engine.queue_direction(Direction.DOWN.value))
        self.assertTrue(engine.queue_direction(Direction.LEFT.value))
        # Phím thứ 3 vượt maxlen=2 bị bỏ qua
        self.assertFalse(engine.queue_direction(Direction.UP.value))

        tick1 = engine.tick()
        self.assertEqual(tick1["status"], GameStatus.PLAYING.value)
        self.assertEqual(tick1["direction"], Direction.DOWN.value)
        self.assertEqual(tick1["snake"][0], [5, 4])

        tick2 = engine.tick()
        self.assertEqual(tick2["status"], GameStatus.PLAYING.value)
        self.assertEqual(tick2["direction"], Direction.LEFT.value)
        self.assertEqual(tick2["snake"][0], [4, 4])

    def test_eat_food_increases_score_length_and_respawns_food(self) -> None:
        engine = GameEngine(session_id="s4", rng=random.Random(3))
        engine.start()
        engine.board.food = (6, 3)

        state = engine.tick()
        self.assertEqual(state["score"], NORMAL_FOOD_SCORE)
        self.assertEqual(state["length"], 4)
        self.assertIn(GameEvent.ATE_FOOD.value, state["events"])
        self.assertIsNotNone(state["food"])
        self.assertNotIn(tuple(state["food"]), engine.snake.occupied_set())

    def test_classic_mode_wall_collision(self) -> None:
        engine = GameEngine(
            session_id="s5",
            mode=GameMode.CLASSIC.value,
            grid_size=15,
            rng=random.Random(4),
        )
        engine.start()
        engine.board.food = (0, 0)
        # Đặt đầu rắn sát mép phải
        engine.snake.body.clear()
        engine.snake.body.extend([(14, 3), (13, 3), (12, 3)])

        state = engine.tick()
        self.assertEqual(state["status"], GameStatus.GAME_OVER.value)
        self.assertEqual(state["death_reason"], DeathReason.HIT_WALL.value)
        self.assertIn(GameEvent.GAME_OVER.value, state["events"])

    def test_wrap_mode_crosses_wall(self) -> None:
        engine = GameEngine(
            session_id="s6",
            mode=GameMode.WRAP.value,
            grid_size=15,
            rng=random.Random(5),
        )
        engine.start()
        engine.board.food = (10, 10)
        engine.snake.body.clear()
        engine.snake.body.extend([(14, 3), (13, 3), (12, 3)])

        state = engine.tick()
        self.assertEqual(state["status"], GameStatus.PLAYING.value)
        self.assertEqual(state["snake"][0], [0, 3])

    def test_obstacle_mode_collision(self) -> None:
        engine = GameEngine(
            session_id="s7",
            mode=GameMode.OBSTACLE.value,
            grid_size=20,
            obstacles=[[6, 3], [6, 4]],
            rng=random.Random(6),
        )
        engine.start()
        engine.board.food = (15, 15)

        state = engine.tick()
        self.assertEqual(state["status"], GameStatus.GAME_OVER.value)
        self.assertEqual(state["death_reason"], DeathReason.HIT_OBSTACLE.value)

    def test_self_collision_and_vacating_tail_rule(self) -> None:
        engine = GameEngine(session_id="s8", rng=random.Random(7))
        engine.start()
        engine.board.food = (15, 15)

        # Tạo hình vuông 4 ô: đầu (5,5), thân (5,6), (4,6), đuôi (4,5); đi sang LEFT -> vào ô đuôi (4,5)
        engine.snake.body.clear()
        engine.snake.body.extend([(5, 5), (5, 6), (4, 6), (4, 5)])
        engine.snake.direction = Direction.LEFT.value
        # Không ăn mồi nên ô đuôi (4,5) rời đi cùng nhịp -> hợp lệ!
        state_safe = engine.tick()
        self.assertEqual(state_safe["status"], GameStatus.PLAYING.value)

        # Thử trường hợp tự cắn vào giữa thân
        engine.snake.body.clear()
        engine.snake.body.extend([(5, 5), (6, 5), (6, 6), (5, 6), (4, 6), (4, 5)])
        engine.snake.direction = Direction.DOWN.value
        state_hit = engine.tick()
        self.assertEqual(state_hit["status"], GameStatus.GAME_OVER.value)
        self.assertEqual(state_hit["death_reason"], DeathReason.HIT_SELF.value)

    def test_pause_and_resume_freezes_snake(self) -> None:
        engine = GameEngine(session_id="s9", rng=random.Random(8))
        engine.start()
        engine.board.food = (15, 15)

        engine.pause()
        self.assertEqual(engine.status, GameStatus.PAUSED.value)
        frozen_state = engine.tick()
        self.assertEqual(frozen_state["snake"][0], [5, 3])

        engine.resume()
        self.assertEqual(engine.status, GameStatus.PLAYING.value)
        moved_state = engine.tick()
        self.assertEqual(moved_state["snake"][0], [6, 3])

    def test_session_manager_lifecycle_and_ttl(self) -> None:
        manager = SessionManager(ttl_seconds=1)
        s1 = manager.create_session(player_name="Thanh Hải")
        self.assertEqual(manager.active_count, 1)
        self.assertIs(manager.get_session(s1.session_id), s1)

        # Giả lập s1 đã hết hạn > 1 giây
        s1.last_active = time.monotonic() - 5
        s2 = manager.create_session(player_name="Trần Hòa")
        self.assertIsNone(manager.get_session(s1.session_id))
        self.assertIs(manager.get_session(s2.session_id), s2)
        self.assertEqual(manager.active_count, 1)

        self.assertTrue(manager.delete_session(s2.session_id))
        self.assertEqual(manager.active_count, 0)

    def test_user_id_propagates_to_state_and_summary(self) -> None:
        manager = SessionManager()
        engine = manager.create_session(player_name="Đình Đức", user_id=7)
        self.assertEqual(engine.user_id, 7)

        state = engine.to_state_dict()
        self.assertEqual(state["user_id"], 7)
        self.assertEqual(state["player_name"], "Đình Đức")

        summary = engine.get_summary()
        self.assertEqual(summary["user_id"], 7)
        self.assertEqual(summary["player_name"], "Đình Đức")

    @patch("services.user_service.execute")
    @patch("services.user_service.query_one")
    def test_get_or_create_user_existing_and_new(self, mock_query_one, mock_execute) -> None:
        # Trường hợp 1: Đã có sẵn trong bảng users
        mock_query_one.return_value = {"id": 3, "username": "Hồng Hạnh"}
        existing = get_or_create_user("  Hồng   Hạnh ")
        self.assertEqual(existing, {"id": 3, "username": "Hồng Hạnh"})
        mock_execute.assert_not_called()

        # Trường hợp 2: Chưa có -> tự INSERT IGNORE rồi trả về bản ghi vừa tạo
        mock_query_one.side_effect = [None, {"id": 4, "username": "Đức Hạnh"}]
        created = get_or_create_user("Đức Hạnh")
        self.assertEqual(created, {"id": 4, "username": "Đức Hạnh"})
        mock_execute.assert_called_once()


if __name__ == "__main__":
    unittest.main()
