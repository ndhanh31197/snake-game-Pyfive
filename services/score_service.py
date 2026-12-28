"""Lưu thành tích và truy vấn bảng xếp hạng từ bảng highscores."""

from typing import Any

from core.db import execute, query_all, query_one

VALID_MODES = {"CLASSIC", "WRAP", "OBSTACLE"}
VALID_DIFFS = {"EASY", "MEDIUM", "HARD"}


# Các ván cũ thiếu user_id được nhóm theo tên.
_ORDER = "score DESC, duration_sec ASC, played_at DESC, id DESC"
_RANKED = f"""
    WITH attempts AS (
        SELECT highscores.*, ROW_NUMBER() OVER (
            PARTITION BY user_id, CASE WHEN user_id IS NULL THEN player_name END
            ORDER BY {_ORDER}
        ) AS attempt_no
        FROM highscores WHERE {{filters}}
    ), leaders AS (
        SELECT attempts.*, ROW_NUMBER() OVER (ORDER BY {_ORDER}) AS position_no
        FROM attempts WHERE attempt_no = 1
    )
"""


def get_scores(mode: str = "ALL", difficulty: str = "ALL", q: str = "",
                user_id: int | None = None, limit: int = 20) -> dict[str, Any]:
    filters = "1=1"
    params: list[Any] = []
    if mode in VALID_MODES:
        filters += " AND mode = %s"
        params.append(mode)
    if difficulty in VALID_DIFFS:
        filters += " AND difficulty = %s"
        params.append(difficulty)
    if q.strip():
        filters += " AND player_name LIKE %s"
        params.append(f"%{q.strip()}%")
    if user_id is not None:
        filters += " AND user_id = %s"
        params.append(user_id)
    sql = _RANKED.format(filters=filters) + """
        SELECT id, user_id, player_name, score, snake_length, duration_sec,
               mode, difficulty, DATE_FORMAT(played_at, '%%d/%%m/%%Y %%H:%%i') AS played_at
        FROM leaders ORDER BY position_no LIMIT %s
    """
    records = query_all(sql, (*params, limit))
    best = records[0]["score"] if records else 0
    return {"records": records, "total": len(records), "best_score": best}


def save_score(session_summary: dict[str, Any]) -> dict[str, Any]:
    s = session_summary
    group = (s["mode"], s["difficulty"])
    row = query_one(
        "SELECT MAX(score) AS best FROM highscores WHERE mode=%s AND difficulty=%s AND user_id=%s",
        (*group, s["user_id"]),
    )
    best = (row or {}).get("best") or 0
    score_id = execute(
        "INSERT INTO highscores (user_id, player_name, score, snake_length, duration_sec, mode, difficulty) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (s["user_id"], s["player_name"], s["score"], s["snake_length"], s["duration_sec"], *group),
    )
    rank = query_one(
        _RANKED.format(filters="mode=%s AND difficulty=%s")
        + "SELECT position_no FROM leaders WHERE user_id=%s",
        (*group, s["user_id"]),
    )
    return {"id": score_id, "rank": rank["position_no"], "is_new_record": s["score"] > best}
