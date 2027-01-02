# Trò chơi Rắn săn mồi trên Web — Pyfive

Đồ án môn Python của nhóm **Pyfive** (5 thành viên: Trần Hòa, Đình Đức, Đức Hạnh, Hồng Hạnh, Thanh Hải).

- **Backend & Luật chơi:** Python 3.11+ + Flask 3.x (tách rõ 4 tầng: `pages/`, `apis/`, `services/`, `core/`)
- **Frontend:** HTML5 `<canvas>` + CSS3 + JavaScript thuần gom ngay trong `pages/` (**không cần cài Node.js / React**)
- **Cơ sở dữ liệu:** MySQL 8.0+ (`PyMySQL` + `python-dotenv`, 4 bảng: `users`, `highscores`, `settings`, `maps`, ánh xạ qua `@dataclass` trong `core/models.py`)

---

## Tài liệu quan trọng (Đọc trước khi code)

- **Hướng dẫn code theo 4 chặng & tra cứu Core/Models (chọn 1 trong 3 định dạng):**
  - **Bản HTML tương tác có animation (khuyên mở bằng Chrome/Edge):** [`docs/DEV_GUIDE.html`](docs/DEV_GUIDE.html)
  - **Bản PDF trực quan (gọn 3 trang A4):** [`docs/Pyfive_Dev_Guide.pdf`](docs/Pyfive_Dev_Guide.pdf)
  - **Bản Markdown đọc nhanh trên GitHub:** [`docs/DEV_GUIDE.md`](docs/DEV_GUIDE.md)
- **Tài liệu Thiết kế Kỹ thuật & Phác họa UI (PDF v1.3):** [`docs/Pyfive_Snake_Technical_Design.pdf`](docs/Pyfive_Snake_Technical_Design.pdf)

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
cmd /c "mysql -u root -p --default-character-set=utf8mb4 < sql\schema.sql"

# 3. Tạo file cấu hình cục bộ .env và điền DB_USER, DB_PASSWORD của máy bạn
copy .env.example .env
notepad .env

# 4. Tạo môi trường ảo Python và cài thư viện
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 5. Chạy kiểm thử tự động
.\.venv\Scripts\pytest.exe

# 6. Khởi động web server tại http://127.0.0.1:5000
.\.venv\Scripts\python.exe main.py
```

---

## 2. Cấu trúc dự án & Phân công phần việc (4 tầng tách biệt)

```text
snake-game-Pyfive/
├── main.py                  # Điểm khởi chạy Flask (:5000)
├── app/__init__.py          # Đăng ký pages/, apis/ & phục vụ tài nguyên tĩnh /static/* từ pages/
├── pages/                   # Tầng giao diện SSR (HTML + CSS + JS + routes trang nằm cạnh nhau)
│   ├── base.html            # Khung chung
│   ├── main.css             # CSS nền & biến màu Sáng/Tối
│   ├── api.js               # Hàm bọc fetch() dùng chung (window.PyfiveApi)
│   ├── lobby/               # routes.py, home.html, home.css, home.js
│   ├── gameplay/            # routes.py, play.html (routes.py, play.html, play.css, play.js)
│   ├── leaderboard/         # routes.py, leaderboard.html (+ leaderboard.css, leaderboard.js)
│   └── settings/            # routes.py, settings.html (+ settings.css, settings.js, sound.js)
├── apis/                    # Tầng REST API thuần JSON dưới tiền tố /api
│   ├── __init__.py          # register_apis(app) -> /api/*
│   ├── lobby.py             # POST /api/users, GET /api/maps
│   ├── gameplay.py          # /api/game/*
│   ├── leaderboard.py       # GET /api/scores
│   └── settings.py          # GET/PUT /api/settings, POST /api/settings/reset
├── services/                # Tầng Service dùng chung (user_service, score_service, settings_service)
├── core/                    # Engine, DB, Models (@dataclass), Constants, SessionManager
├── sql/schema.sql           # Tạo 4 bảng: users, highscores, settings, maps
└── tests/                   # Unit test bằng pytest
```

| Thành viên | Phần việc | Nhánh Git | Thư mục / File phụ trách |
| --- | --- | --- | --- |
| **Đình Đức** | Phần Lõi chung (Core) | `feat/core` | `main.py`, `app/__init__.py`, `core/*`, `services/user_service.py`, `sql/schema.sql`, `pages/base.html`, `pages/main.css`, `pages/api.js`, `tests/test_core_engine.py`, `tests/test_models.py` |
| **Hồng Hạnh** | Trang chủ (Lobby) *(đã hoàn thiện)* | `feat/lobby` | `pages/lobby/*`, `apis/lobby.py`, `tests/test_lobby.py` |
| **Thanh Hải** | Chơi game & Canvas | `feat/gameplay` | `pages/gameplay/*`, `apis/gameplay.py`, `tests/test_gameplay.py` |
| **Trần Hòa** | Cài đặt, Luật chơi & Âm thanh | `feat/settings` | `pages/settings/*`, `apis/settings.py`, `services/settings_service.py`, `tests/test_settings.py` |
| **Đức Hạnh** | Bảng xếp hạng | `feat/leaderboard` | `pages/leaderboard/*`, `apis/leaderboard.py`, `services/score_service.py`, `tests/test_leaderboard.py` |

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
1. Không đẩy code trực tiếp lên `main` khi đang phát triển tính năng mới.
2. Luồng phụ thuộc 1 chiều: `pages/` & `apis/` &rarr; `services/` &rarr; `core/` (không gọi chéo giữa các file trong `apis/*` hay `pages/*`).
3. Không đẩy file `.env` hay mật khẩu thật lên Git.
4. Mọi câu lệnh SQL bắt buộc dùng tham số `%s` qua `core/db.py` (không cộng chuỗi trực tiếp).
