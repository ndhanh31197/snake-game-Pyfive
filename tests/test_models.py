"""Kiểm thử tự động cho 4 lớp Entity trong core/models.py."""

from datetime import datetime
import unittest

from core.models import GameMap, HighScore, User, UserSettings


class TestCoreModels(unittest.TestCase):
    def test_user_from_row_and_to_dict(self) -> None:
        row = {
            "id": 2,
            "username": "Đình Đức",
            "created_at": datetime(2026, 12, 22, 22, 15, 0),
        }
        user = User.from_row(row)
        self.assertEqual(user.id, 2)
        self.assertEqual(user.username, "Đình Đức")
        self.assertEqual(user.created_at, "2026-12-22 22:15:00")
        self.assertEqual(user.to_dict(), {"id": 2, "username": "Đình Đức"})
        self.assertEqual(
            user.to_dict(include_created_at=True),
            {
                "id": 2,
                "username": "Đình Đức",
                "created_at": "2026-12-22 22:15:00",
            },
        )

    def test_highscore_from_row_and_insert_params(self) -> None:
        row = {
            "id": 10,
            "user_id": 3,
            "player_name": "Đức Hạnh",
            "score": 180,
            "snake_length": 21,
            "duration_sec": 74,
            "mode": "CLASSIC",
            "difficulty": "MEDIUM",
            "played_at": datetime(2026, 12, 22, 20, 30, 5),
        }
        item = HighScore.from_row(row)
        self.assertEqual(item.id, 10)
        self.assertEqual(item.user_id, 3)
        self.assertEqual(item.played_at, "2026-12-22 20:30:05")
        self.assertEqual(
            item.to_insert_params(),
            (3, "Đức Hạnh", 180, 21, 74, "CLASSIC", "MEDIUM"),
        )
        self.assertEqual(item.to_dict()["played_at"], "2026-12-22 20:30:05")

    def test_user_settings_converts_mysql_tinyint_to_bool(self) -> None:
        row = {
            "id": 1,
            "user_id": 4,
            "theme": "dark",
            "grid_size": 25,
            "show_grid": 0,
            "sound_on": 1,
        }
        cfg = UserSettings.from_row(row)
        self.assertIs(cfg.show_grid, False)
        self.assertIs(cfg.sound_on, True)
        self.assertEqual(cfg.to_upsert_params(), (4, "dark", 25, False, True))
        self.assertEqual(
            cfg.to_dict(),
            {
                "user_id": 4,
                "theme": "dark",
                "grid_size": 25,
                "show_grid": False,
                "sound_on": True,
            },
        )

        default_cfg = UserSettings.default(user_id=9)
        self.assertEqual(default_cfg.user_id, 9)
        self.assertEqual(default_cfg.theme, "light")
        self.assertEqual(default_cfg.grid_size, 20)

    def test_game_map_parses_json_string_bytes_and_list(self) -> None:
        m_str = GameMap.from_row(
            {
                "id": "cross_center",
                "name": "Chữ thập giữa sân",
                "grid_size": 20,
                "obstacles_json": "[[9, 7], [9, 8]]",
            }
        )
        self.assertEqual(m_str.obstacles, [[9, 7], [9, 8]])
        self.assertEqual(
            m_str.to_dict(include_obstacles=False),
            {"id": "cross_center", "name": "Chữ thập giữa sân", "grid_size": 20},
        )

        m_bytes = GameMap.from_row(
            {
                "id": "twin_walls",
                "name": "Hai tường",
                "grid_size": 20,
                "obstacles_json": b"[[6,6],[6,7]]",
            }
        )
        self.assertEqual(m_bytes.obstacles, [[6, 6], [6, 7]])

        m_list = GameMap.from_row(
            {
                "id": "mini",
                "name": "Mini",
                "grid_size": 15,
                "obstacles": [[1, 2]],
            }
        )
        self.assertEqual(m_list.obstacles, [[1, 2]])


if __name__ == "__main__":
    unittest.main()
