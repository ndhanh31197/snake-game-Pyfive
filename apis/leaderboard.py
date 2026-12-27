"""REST API Bảng xếp hạng & điểm số — Đức Hạnh.

Gắn dưới tiền tố /api:
- GET  /api/scores
- POST /api/scores (lưu điểm theo session_id khi ván đã kết thúc)

Chỉ import từ core/* và services/*.
"""

from flask import Blueprint, jsonify, request

from core.constants import GameStatus
from core.session_manager import session_manager
from services import score_service

leaderboard_api_bp = Blueprint("leaderboard_api", __name__)


@leaderboard_api_bp.get("/scores")
def list_scores():
    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)
    return jsonify(score_service.get_scores(
        mode=request.args.get("mode", "ALL"),
        difficulty=request.args.get("difficulty", "ALL"),
        q=request.args.get("q", ""),
        user_id=request.args.get("user_id", type=int),
        limit=limit,
    ))


@leaderboard_api_bp.post("/scores")
def post_score():
    body = request.get_json(silent=True) or {}
    session_id = body.get("session_id")
    engine = session_manager.get_session(session_id) if session_id else None
    if engine is None:
        return jsonify({"error": "Không tìm thấy phiên chơi"}), 404
    if engine.status != GameStatus.GAME_OVER.value:
        return jsonify({"error": "Ván chơi chưa kết thúc"}), 400

    if engine.score_result is None:
        summary = engine.get_summary()
        if summary["score"] <= 0:
            return jsonify({"error": "Ván 0 điểm không được lưu"}), 400
        engine.score_result = score_service.save_score(summary)
    return jsonify(engine.score_result)