"""Blueprint Bảng xếp hạng & API điểm số (Đức Hạnh phụ trách)."""

from flask import Blueprint, jsonify, render_template, request

from core.constants import GameStatus
from core.session_manager import session_manager
from features.leaderboard import score_service

leaderboard_bp = Blueprint("leaderboard", __name__)


@leaderboard_bp.get("/leaderboard")
def leaderboard_page():
    """Hiển thị Màn hình 4 — Bảng xếp hạng điểm cao."""
    return render_template("leaderboard.html")


@leaderboard_bp.get("/api/scores")
def list_scores():
    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)
    return jsonify(score_service.get_scores(
        mode=request.args.get("mode", "ALL"),
        difficulty=request.args.get("difficulty", "ALL"),
        q=request.args.get("q", ""),
        user_id=request.args.get("user_id", type=int),
        limit=limit,
    ))


@leaderboard_bp.post("/api/scores")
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