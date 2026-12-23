"""Route hiển thị Màn hình 4 — Bảng xếp hạng điểm cao (Đức Hạnh)."""

from flask import Blueprint, render_template

leaderboard_page_bp = Blueprint("leaderboard_page", __name__)


@leaderboard_page_bp.get("/leaderboard")
def leaderboard_page():
    """Hiển thị Màn hình 4 — Bảng xếp hạng điểm cao."""
    return render_template("leaderboard/leaderboard.html")
