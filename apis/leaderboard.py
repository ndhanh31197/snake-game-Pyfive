"""REST API Bảng xếp hạng & điểm số — Đức Hạnh.

Gắn dưới tiền tố /api:
- GET  /api/scores
- POST /api/scores (tùy chọn nếu cần lưu qua API theo session_id)

Hiện tại chỉ trả dữ liệu giả (mock). Chỉ import từ core/* và services/*.
"""

from flask import Blueprint, jsonify, request

from core.constants import GameStatus
from core.db import query_all, query_one
from core.models import HighScore
from core.session_manager import session_manager
from services.score_service import save_score

leaderboard_api_bp = Blueprint("leaderboard_api", __name__)


# TODO (Đức Hạnh): Hoàn thiện GET /scores (lọc mode, difficulty, q, user_id, limit)
# và các hàm truy vấn/lưu trong services/score_service.py.
@leaderboard_api_bp.get("/scores")
def list_scores():
    return jsonify({"records": [], "total": 0, "best_score": 0, "mock": True})
