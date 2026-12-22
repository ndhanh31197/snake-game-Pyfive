"""Blueprint Bảng xếp hạng & API điểm số (Đức Hạnh phụ trách).

Hiện tại chỉ trả dữ liệu giả (mock) để web chạy lên được ngay.
Các hàm core & service cần dùng đã được import sẵn bên dưới — xem docs/DEV_GUIDE.md.
"""

from flask import Blueprint, jsonify, render_template, request

from core.constants import GameStatus
from core.db import query_all, query_one
from core.session_manager import session_manager
from features.leaderboard.score_service import save_score

leaderboard_bp = Blueprint("leaderboard", __name__)


@leaderboard_bp.get("/leaderboard")
def leaderboard_page():
    """Hiển thị Màn hình 4 — Bảng xếp hạng điểm cao."""
    return render_template("leaderboard.html")


# TODO (Đức Hạnh): Hoàn thiện GET /api/scores (lọc mode, difficulty, q, user_id, limit)
# và POST /api/scores (lấy engine từ session_manager.get_session(session_id) rồi gọi save_score()).
@leaderboard_bp.get("/api/scores")
def list_scores():
    return jsonify({"records": [], "total": 0, "best_score": 0, "mock": True})
