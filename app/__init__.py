"""Khởi tạo ứng dụng Flask và đăng ký tách biệt 2 tầng: pages/ (UI + assets) & apis/ (REST JSON)."""

from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

ROOT_DIR = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT_DIR / "pages"

# Chỉ cho phép phục vụ các định dạng tài nguyên tĩnh an toàn từ thư mục pages/
# (tuyệt đối chặn truy cập trực tiếp file .py và .html qua /static/...)
ALLOWED_STATIC_EXTENSIONS = frozenset(
    {
        ".css",
        ".js",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".svg",
        ".ico",
        ".webp",
        ".woff",
        ".woff2",
        ".ttf",
        ".mp3",
        ".wav",
        ".ogg",
    }
)


def create_app() -> Flask:
    """Tạo và cấu hình instance Flask dùng chung cho toàn dự án."""
    app = Flask(
        __name__,
        template_folder=str(PAGES_DIR),
        static_folder=None,
    )
    app.json.ensure_ascii = False

    @app.get("/static/<path:filename>", endpoint="static")
    def serve_page_asset(filename: str):
        """Phục vụ CSS/JS/hình ảnh đặt ngay trong pages/ (chặn .py, .html)."""
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_STATIC_EXTENSIONS:
            abort(404)
        return send_from_directory(PAGES_DIR, filename)

    # Đăng ký tách biệt tầng giao diện (pages/) và tầng REST API (/api/*)
    from apis import register_apis
    from pages import register_pages

    register_pages(app)
    register_apis(app)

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
