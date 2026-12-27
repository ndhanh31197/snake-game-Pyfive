"""Tầng Service dùng chung cho toàn bộ ứng dụng (chỉ gọi xuống core/*, không gọi apis/* hay pages/*).

- user_service.py     : Hồ sơ người chơi nhanh (bảng users) — Đình Đức
- score_service.py    : Lưu & truy vấn điểm xếp hạng (bảng highscores) — Đức Hạnh
- settings_service.py : Đọc/cập nhật cấu hình theo user_id (bảng settings) — Trần Hòa
"""
