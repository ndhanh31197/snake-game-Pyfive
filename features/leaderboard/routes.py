"""Blueprint Bảng xếp hạng & API điểm số (Đức Hạnh phụ trách).

Hiện tại chỉ trả dữ liệu giả (mock) để web chạy lên được ngay.
Chỉ import từ core/* và services/* — tuyệt đối không import chéo sang features/*.
"""

from flask import Blueprint, jsonify, render_template, request

from core.constants import GameStatus
from core.db import query_all, query_one
from core.models import HighScore
from core.session_manager import session_manager
from services.score_service import save_score

leaderboard_bp = Blueprint("leaderboard", __name__)


@leaderboard_bp.get("/leaderboard")
def leaderboard_page():
    """Hiển thị Màn hình 4 — Bảng xếp hạng điểm cao."""
    return render_template("leaderboard.html")


# TODO (Đức Hạnh): Hoàn thiện GET /api/scores (lọc mode, difficulty, q, user_id, limit)
# và các hàm truy vấn/lưu trong services/score_service.py.
@leaderboard_bp.get("/api/scores")
def list_scores():
    return jsonify({"records": [], "total": 0, "best_score": 0, "mock": True})
