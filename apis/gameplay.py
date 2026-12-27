"""REST API Chơi game & điều khiển ván chơi — Thanh Hải.

Gắn dưới tiền tố /api/game:
- GET    /api/game/health
- POST   /api/game/start
- POST   /api/game/direction
- POST   /api/game/tick
- POST   /api/game/pause
- DELETE /api/game/<session_id>

Hiện tại chỉ có route health (mock). Chỉ import từ core/* và services/*.
"""

import json

from flask import Blueprint, jsonify, request

from core.constants import Difficulty, Direction, GameMode, GameStatus
from core.db import query_one
from core.models import GameMap
from core.session_manager import session_manager
from services.score_service import save_score
from services.settings_service import get_current_settings
from services.user_service import get_or_create_user

gameplay_api_bp = Blueprint("gameplay_api", __name__, url_prefix="/game")


# TODO (Thanh Hải): Triển khai các API sau bằng session_manager & các hàm đã import sẵn:
# - POST /start
# - POST /direction
# - POST /tick  (khi engine.status == GameStatus.GAME_OVER.value và engine.score > 0, gọi save_score(engine.get_summary()))
# - POST /pause
# - DELETE /<session_id>
@gameplay_api_bp.get("/health")
def gameplay_health():
    return jsonify({"ok": True, "feature": "gameplay"})
