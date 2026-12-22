"""Khởi tạo ứng dụng Flask và đăng ký 4 Blueprint độc lập."""

from pathlib import Path

from flask import Flask, jsonify, request

ROOT_DIR = Path(__file__).resolve().parent.parent


def create_app() -> Flask:
    """Tạo và cấu hình instance Flask dùng chung cho toàn dự án."""
    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "templates"),
        static_folder=str(ROOT_DIR / "static"),
    )
    app.json.ensure_ascii = False

    # Đăng ký 4 Blueprint của 4 tính năng (không cần sửa file này khi làm feature)
    from features.gameplay.routes import gameplay_bp
    from features.leaderboard.routes import leaderboard_bp
    from features.lobby.routes import lobby_bp
    from features.settings.routes import settings_bp

    app.register_blueprint(lobby_bp)
    app.register_blueprint(gameplay_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(settings_bp)

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Không tìm thấy đường dẫn API."}), 404
        return "404 — Trang không tồn tại.", 404

    @app.errorhandler(500)
    def handle_server_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Lỗi hệ thống phía máy chủ."}), 500
        return "500 — Đã xảy ra lỗi phía máy chủ.", 500

    return app
