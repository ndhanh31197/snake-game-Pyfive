"""Route hiển thị Màn hình 1 — Trang chủ / Sảnh chờ (Hồng Hạnh)."""

from flask import Blueprint, render_template

lobby_page_bp = Blueprint("lobby_page", __name__)


@lobby_page_bp.get("/")
def home_page():
    """Hiển thị Màn hình 1 — Trang chủ / Sảnh chọn chế độ."""
    return render_template("lobby/home.html")
