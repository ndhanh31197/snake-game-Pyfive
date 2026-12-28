"""Điều khiển từng phiên Snake qua /api/game."""


from flask import Blueprint, current_app, jsonify, request
from pymysql import MySQLError

from core.constants import Difficulty, Direction, GameMode, GameStatus
from core.db import query_one
from core.models import GameMap
from core.session_manager import session_manager
from services.score_service import save_score
from services.settings_service import get_current_settings
from services.user_service import get_user_by_id

gameplay_api_bp = Blueprint("gameplay_api", __name__, url_prefix="/game")


@gameplay_api_bp.get("/health")
def gameplay_health():
    return jsonify(ok=True, feature="gameplay")


@gameplay_api_bp.post("/start")
def start():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("player_name", ""), str):
        return jsonify(error="Thông tin người chơi không hợp lệ."), 400
    mode = data.get("mode", "CLASSIC")
    difficulty = data.get("difficulty", "EASY")
    if not isinstance(mode, str) or mode not in GameMode.__members__:
        return jsonify(error="Chế độ không hợp lệ."), 400
    if not isinstance(difficulty, str) or difficulty not in Difficulty.__members__:
        return jsonify(error="Độ khó không hợp lệ."), 400

    user = None
    board = None
    try:
        if data.get("user_id"):
            uid = str(data["user_id"])
            if not uid.isdecimal() or len(uid) > 10:
                return jsonify(error="Mã người chơi không hợp lệ."), 400
            user = get_user_by_id(int(uid))
            if not user:
                return jsonify(error="Không tìm thấy người chơi."), 404
        settings = get_current_settings(user["id"] if user else 1)
        if mode == "OBSTACLE":
            key = data.get("map_id")
            if key == "practice":
                cells = [[x, y] for x in range(6, 14) for y in (7, 13)]
                board = GameMap("practice", "Sân tập", 20, cells)
            elif isinstance(key, str) and key:
                row = query_one("SELECT * FROM maps WHERE id = %s", (key,))
                if row:
                    board = GameMap.from_row(row)
            if board is None:
                return jsonify(error="Hãy chọn lại bản đồ từ trang chủ."), 400
    except MySQLError:
        return jsonify(error="Không thể kết nối MySQL. Hãy thử lại từ trang chủ."), 503

    engine = session_manager.create_session(
        player_name=user["username"] if user else data.get("player_name"),
        user_id=user["id"] if user else None,
        mode=mode, difficulty=difficulty,
        grid_size=board.grid_size if board else settings["grid_size"],
        obstacles=board.obstacles if board else None,
    )
    state = engine.start()
    if data.get("paused") is True:
        engine.pause()
        state = engine.to_state_dict()
    state["show_grid"] = settings["show_grid"]
    return jsonify(state)


@gameplay_api_bp.post("/direction")
@gameplay_api_bp.post("/pause")
@gameplay_api_bp.post("/tick")
def update():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("session_id"), str):
        return jsonify(error="Thiếu mã phiên chơi."), 400
    game = session_manager.get_session(data["session_id"])
    if not game:
        return jsonify(error="Phiên đã hết hạn. Hãy chơi lại."), 404

    action = request.path.rsplit("/", 1)[-1]
    with game.update_lock:
        if action == "pause":
            paused = data.get("paused", game.status == GameStatus.PLAYING)
            if not isinstance(paused, bool):
                return jsonify(error="Trạng thái không hợp lệ."), 400
            game.pause() if paused else game.resume()
            return jsonify(game.to_state_dict())
        if action == "direction" or "direction" in data:
            direction = data.get("direction")
            if not isinstance(direction, str) or direction not in Direction.__members__:
                return jsonify(error="Hướng không hợp lệ."), 400
            accepted = game.queue_direction(direction)
            if action == "direction":
                return jsonify(accepted=accepted)
        state = game.tick()
        if "GAME_OVER" in state["events"] and game.score and game.user_id:
            try:
                game.score_result = save_score(game.get_summary())
            except MySQLError:
                current_app.logger.exception("Không lưu được điểm")
                game.score_result = {"error": "Không lưu được điểm lên máy chủ."}
            state["score_result"] = game.score_result
        return jsonify(state)


@gameplay_api_bp.delete("/<session_id>")
def remove(session_id):
    return jsonify(deleted=session_manager.delete_session(session_id))
