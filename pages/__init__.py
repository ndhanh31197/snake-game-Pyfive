"""Đăng ký toàn bộ Blueprint trang giao diện (SSR HTML) trong thư mục pages/."""

from flask import Flask


def register_pages(app: Flask) -> None:
    """Đăng ký 4 trang chính: Trang chủ, Chơi game, Bảng xếp hạng, Cài đặt."""
    from pages.gameplay.routes import gameplay_page_bp
    from pages.leaderboard.routes import leaderboard_page_bp
    from pages.lobby.routes import lobby_page_bp
    from pages.settings.routes import settings_page_bp

    app.register_blueprint(lobby_page_bp)
    app.register_blueprint(gameplay_page_bp)
    app.register_blueprint(leaderboard_page_bp)
    app.register_blueprint(settings_page_bp)
