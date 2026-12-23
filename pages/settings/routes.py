"""Route hiển thị Màn hình 5 — Cài đặt & Luật chơi (Trần Hòa)."""

from flask import Blueprint, render_template

settings_page_bp = Blueprint("settings_page", __name__)


@settings_page_bp.get("/settings")
def settings_page():
    """Hiển thị Màn hình 5 — Cài đặt & Luật chơi."""
    return render_template("settings/settings.html")
