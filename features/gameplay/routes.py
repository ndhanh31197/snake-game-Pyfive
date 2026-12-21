"""Blueprint Chơi game & API điều khiển ván chơi (Thanh Hải phụ trách).

Hiện tại chỉ có trang khung và route health (mock).
Các hàm core & hợp đồng lưu điểm/cài đặt đã được import sẵn bên dưới — xem docs/DEV_GUIDE.md.
"""

import json

from flask import Blueprint, jsonify, render_template, request

from core.constants import Difficulty, Direction, GameMode, GameStatus
from core.db import query_one
from core.session_manager import session_manager
from core.user_service import get_or_create_user
from features.leaderboard.score_service import save_score
from features.settings.settings_service import get_current_settings

gameplay_bp = Blueprint("gameplay", __name__)


@gameplay_bp.get("/play")
def play_page():
    """Hiển thị Màn hình 2 & 3 — Khung chơi game Canvas & hộp thoại Pause/Game Over."""
    return render_template("play.html")


# TODO (Thanh Hải): Triển khai các API sau bằng session_manager & các hàm đã import sẵn:
# - POST /api/game/start
# - POST /api/game/direction
# - POST /api/game/tick  (khi engine.status == GameStatus.GAME_OVER.value và engine.score > 0, gọi save_score(engine.get_summary()))
# - POST /api/game/pause
# - DELETE /api/game/<session_id>
@gameplay_bp.get("/api/game/health")
def gameplay_health():
    return jsonify({"ok": True, "feature": "gameplay"})
