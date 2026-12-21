# Trò chơi Rắn săn mồi trên Web — Pyfive

Đồ án môn Python của nhóm **Pyfive** (5 thành viên: Trần Hòa, Đình Đức, Đức Hạnh, Hồng Hạnh, Thanh Hải).

- **Backend & Luật chơi:** Python 3.11+ + Flask 3.x (chia 4 Blueprint độc lập)
- **Frontend:** HTML5 `<canvas>` + CSS3 + JavaScript thuần (**không cần cài Node.js / React**)
- **Cơ sở dữ liệu:** MySQL 8.0+ (`PyMySQL` + `python-dotenv`, 4 bảng: `users`, `highscores`, `settings`, `maps`)

---

## Tài liệu quan trọng (Đọc trước khi code)

- **Wiki hướng dẫn code Feature & tra cứu Core (chọn 1 trong 3 định dạng):**
  - **Bản HTML tương tác có animation (khuyên mở trên trình duyệt):** [`docs/DEV_GUIDE.html`](docs/DEV_GUIDE.html) — nhấp đúp mở thẳng bằng Chrome/Edge, có sơ đồ luồng chạy động theo từng thành viên, mô phỏng trực tiếp 1 nhịp `engine.tick()` + JSON theo thời gian thực, copy mẫu SQL 1 chạm và nút đổi Sáng/Tối.
  - **Bản PDF trực quan (dàn trang A4 để tải đọc/in):** [`docs/Pyfive_Dev_Guide.pdf`](docs/Pyfive_Dev_Guide.pdf)
  - **Bản Markdown đọc nhanh ngay trên GitHub:** [`docs/DEV_GUIDE.md`](docs/DEV_GUIDE.md)
- **Tài liệu Thiết kế Kỹ thuật & Phác họa UI (PDF v1.2):** [`docs/Pyfive_Snake_Technical_Design.pdf`](docs/Pyfive_Snake_Technical_Design.pdf)
  - Sơ đồ kiến trúc, sơ đồ luồng, hình vẽ đánh số chi tiết cho cả 5 màn hình và danh sách API từng màn.

---

## 1. Cài đặt & chạy thử trên máy cá nhân

### Yêu cầu
- **Python 3.11 / 3.12** (tick **Add python.exe to PATH** khi cài trên Windows)
- **MySQL 8.0+** đang chạy cục bộ

### Chạy lần đầu (Windows PowerShell)
```powershell
# 1. Tải dự án về máy
git clone https://github.com/ndhanh31197/snake-game-Pyfive.git
cd snake-game-Pyfive

# 2. Tạo CSDL snake_pyfive & dữ liệu mẫu (chỉ chạy 1 lần)
mysql -u root -p < sql/schema.sql

# 3. Tạo file cấu hình cục bộ .env và điền DB_USER, DB_PASSWORD của máy bạn
copy .env.example .env

# 4. Tạo môi trường ảo Python và cài thư viện
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 5. Chạy kiểm thử tự động
.\.venv\Scripts\pytest.exe

# 6. Khởi động web server tại http://127.0.0.1:5000
.\.venv\Scripts\python.exe main.py
```

---

## 2. Phân công phần việc, nhánh Git & phạm vi file

> Hiện tại các file trong `features/*` chỉ trả **dữ liệu giả (mock)** để khung web chạy lên ngay. Mỗi thành viên tách nhánh riêng và tự code phần tính năng của mình (xem hướng dẫn chi tiết ở [`docs/DEV_GUIDE.md`](docs/DEV_GUIDE.md)).

| Thành viên | Phần việc | Nhánh Git | Thư mục / File phụ trách |
| --- | --- | --- | --- |
| **Đình Đức** | Phần Lõi chung (Core) | `feat/core` | `main.py`, `app/__init__.py`, `core/*`, `sql/schema.sql`, `.env.example`, `templates/base.html`, `static/css/main.css`, `static/js/api.js`, `tests/test_core_engine.py` |
| **Thanh Hải** | Tính năng 1: Chơi game & Canvas | `feat/gameplay` | `features/gameplay/*`, `templates/play.html`, `static/css/game.css`, `static/js/canvas.js`, `static/js/game_client.js`, `tests/test_gameplay.py` |
| **Trần Hòa** | Tính năng 2: Cài đặt, Luật chơi & Âm thanh | `feat/settings` | `features/settings/*`, `templates/settings.html`, `static/css/settings.css`, `static/js/settings.js`, `static/js/sound.js`, `tests/test_settings.py` |
| **Hồng Hạnh** | Tính năng 3: Trang chủ (Lobby) | `feat/lobby` | `features/lobby/routes.py`, `templates/home.html`, `static/css/home.css`, `static/js/home.js`, `tests/test_lobby.py` |
| **Đức Hạnh** | Tính năng 4: Bảng xếp hạng | `feat/leaderboard` | `features/leaderboard/*`, `templates/leaderboard.html`, `static/css/leaderboard.css`, `static/js/leaderboard.js`, `tests/test_leaderboard.py` |

---

## 3. Quy trình Git cơ bản

```powershell
# Cập nhật main và tạo nhánh riêng
git checkout main
git pull origin main
git checkout -b feat/<ten-tinh-nang>

# Trước khi đẩy code: chạy pytest và kiểm tra chỉ sửa đúng file thuộc phần mình
.\.venv\Scripts\pytest.exe
git status

# Commit & push nhánh, sau đó tạo Pull Request vào main trên GitHub
git add .
git commit -m "feat(<tinh-nang>): mo ta ngan gon"
git push -u origin feat/<ten-tinh-nang>
```

**4 quy tắc chung:**
1. Không đẩy code trực tiếp lên `main`.
2. Không sửa vào `core/*`, `app/__init__.py`, `sql/schema.sql`, `templates/base.html` nếu chưa trao đổi với nhóm.
3. Không đẩy file `.env` hay mật khẩu thật lên Git.
4. Mọi câu lệnh SQL bắt buộc dùng tham số `%s` qua `core/db.py` (không cộng chuỗi trực tiếp).
