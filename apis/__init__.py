"""Tầng REST API thuần JSON — tất cả đều gắn dưới tiền tố /api."""

from flask import Blueprint, Flask


def register_apis(app: Flask) -> None:
    """Đăng ký 4 API Blueprint con vào Blueprint cha /api.

    Sau này muốn đổi sang /api/v1 hoặc gắn middleware Auth/CORS cho riêng API
    chỉ cần sửa đúng tại đây (không ảnh hưởng tầng pages/).
    """
    from apis.gameplay import gameplay_api_bp
    from apis.leaderboard import leaderboard_api_bp
    from apis.lobby import lobby_api_bp
    from apis.settings import settings_api_bp

    api_bp = Blueprint("api", __name__, url_prefix="/api")
    api_bp.register_blueprint(lobby_api_bp)
    api_bp.register_blueprint(gameplay_api_bp)
    api_bp.register_blueprint(leaderboard_api_bp)
    api_bp.register_blueprint(settings_api_bp)
    app.register_blueprint(api_bp)
