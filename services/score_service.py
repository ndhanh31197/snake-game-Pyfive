"""Ghi thành tích của ván đã kết thúc."""

from typing import Any

from core.db import execute, query_one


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
        "SELECT COUNT(*) + 1 AS position_no FROM highscores WHERE mode=%s AND difficulty=%s "
        "AND (score>%s OR (score=%s AND duration_sec<%s))",
        (*group, s["score"], s["score"], s["duration_sec"]),
    )
    return {"id": score_id, "rank": rank["position_no"], "is_new_record": s["score"] > best}
