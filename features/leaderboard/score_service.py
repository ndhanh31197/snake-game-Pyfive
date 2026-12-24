"""Xử lý lưu và truy vấn bảng xếp hạng từ bảng highscores (Đức Hạnh phụ trách).

Các hàm thao tác MySQL đã được import sẵn bên dưới — xem mẫu SQL trong docs/DEV_GUIDE.md.
"""

from typing import Any

from core.db import execute, query_all, query_one

VALID_MODES = {"CLASSIC", "WRAP", "OBSTACLE"}
VALID_DIFFS = {"EASY", "MEDIUM", "HARD"}


def get_scores(mode: str = "ALL", difficulty: str = "ALL", q: str = "",
                user_id: int | None = None, limit: int = 20) -> dict[str, Any]:
    sql = (
        "SELECT id, user_id, player_name, score, snake_length, duration_sec, "
        "mode, difficulty, "
        "DATE_FORMAT(played_at, '%%d/%%m/%%Y %%H:%%i') AS played_at "
        "FROM highscores WHERE 1=1"
    )
    params: list[Any] = []
    if mode in VALID_MODES:
        sql += " AND mode = %s"
        params.append(mode)
    if difficulty in VALID_DIFFS:
        sql += " AND difficulty = %s"
        params.append(difficulty)
    if q.strip():
        sql += " AND player_name LIKE %s"
        params.append(f"%{q.strip()}%")
    if user_id is not None:
        sql += " AND user_id = %s"
        params.append(user_id)
    sql += " ORDER BY score DESC, duration_sec ASC, highscores.played_at DESC LIMIT %s"
    params.append(limit)

    records = query_all(sql, tuple(params))
    best = query_one("SELECT COALESCE(MAX(score), 0) AS best FROM highscores")["best"]
    return {"records": records, "total": len(records), "best_score": best}


def save_score(session_summary: dict[str, Any]) -> dict[str, Any]:
    """Hợp đồng hàm chung để lưu điểm khi ván chơi kết thúc (GAME_OVER).

    Tham số session_summary gồm:
        user_id, player_name, score, snake_length, duration_sec, mode, difficulty

    """
    s = session_summary
    old_best = query_one(
        "SELECT COALESCE(MAX(score), 0) AS best FROM highscores "
        "WHERE mode = %s AND difficulty = %s",
        (s["mode"], s["difficulty"]),
    )["best"]

    new_id = execute(
        "INSERT INTO highscores "
        "(user_id, player_name, score, snake_length, duration_sec, mode, difficulty) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (s.get("user_id"), s["player_name"], s["score"], s["snake_length"],
            s["duration_sec"], s["mode"], s["difficulty"]),
    )

    row = query_one(
        "SELECT COUNT(*) + 1 AS rnk FROM highscores "
        "WHERE mode = %s AND difficulty = %s AND id <> %s "
        "AND (score > %s OR (score = %s AND duration_sec < %s))",
        (s["mode"], s["difficulty"], new_id, s["score"], s["score"], s["duration_sec"]),
    )
    return {"id": new_id, "rank": row["rnk"], "is_new_record": s["score"] > old_best}
