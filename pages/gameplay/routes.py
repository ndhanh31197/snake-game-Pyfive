"""Route hiển thị Màn hình 2 & 3 — Chơi game Canvas & Overlay (Thanh Hải)."""

from flask import Blueprint, render_template

gameplay_page_bp = Blueprint("gameplay_page", __name__)


@gameplay_page_bp.get("/play")
def play_page():
    """Hiển thị Màn hình 2 & 3 — Khung chơi game Canvas & hộp thoại Pause/Game Over."""
    return render_template("gameplay/play.html")
