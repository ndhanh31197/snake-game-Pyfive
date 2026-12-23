# Hành trình 4 bước để code xong 1 Feature — Snake Pyfive (v1.3)

> **Mẹo:** Mở [`docs/DEV_GUIDE.html`](DEV_GUIDE.html) bằng Chrome/Edge để xem bản trực quan có animation luồng chạy và mô phỏng sống `engine.tick()`, hoặc xem bản PDF gọn 3 trang tại [`docs/Pyfive_Dev_Guide.pdf`](Pyfive_Dev_Guide.pdf).

Dự án tách rạch ròi thành **4 tầng**: `pages/` (HTML + CSS + JS + route trang), `apis/` (REST JSON dưới `/api`), `services/` (nghiệp vụ dùng chung) và `core/` (DB, Models `@dataclass`, Game Engine). Bạn không cần đọc code bên trong `core/` — chỉ cần đi lần lượt **4 chặng dưới đây**.

---

## Chặng 1: Hiểu luồng chạy & xác định đúng file của bạn

Mọi tính năng đều đi theo đúng 1 chiều phụ thuộc sạch (tuyệt đối không gọi chéo ngang nhau):

```text
Trình duyệt mở pages/<tên>/*.html (+ *.css, *.js gọi PyfiveApi)
  -> REST API trong apis/<tên>.py (đăng ký sẵn dưới tiền tố /api)
    -> Nghiệp vụ dùng chung trong services/*.py
      -> Hạ tầng lõi core/ (db.py, models.py, session_manager.py, game_engine.py)
        -> MySQL (4 bảng, không FK cứng) hoặc RAM (GameEngine)
```

| Thành viên / Nhánh | File bạn sửa | Hàm Core / Service đã import sẵn | Mục tiêu cần hoàn thiện |
| --- | --- | --- | --- |
| **Hồng Hạnh**<br/>`feat/lobby` *(đã xong)* | `pages/lobby/*`, `apis/lobby.py`, `tests/test_lobby.py` | `get_or_create_user`, `query_all`, `User`, `GameMap` | Trang chủ chọn chế độ, tạo user nhanh & tải danh sách bản đồ. |
| **Thanh Hải**<br/>`feat/gameplay` | `pages/gameplay/*`, `apis/gameplay.py`, `tests/test_gameplay.py` | `session_manager`, `query_one`, `GameMap`, `get_or_create_user`, `save_score`, `get_current_settings` | Viết 5 API `/api/game/*`, vẽ Canvas + điều khiển phím + 2 overlay Pause / Game Over. |
| **Đức Hạnh**<br/>`feat/leaderboard` | `pages/leaderboard/*`, `apis/leaderboard.py`, `services/score_service.py`, `tests/test_leaderboard.py` | `query_all`, `query_one`, `execute`, `HighScore`, `session_manager` | Hoàn thiện `save_score()` (lưu kèm `user_id`), lọc `GET /api/scores` + bảng Top 20. |
| **Trần Hòa**<br/>`feat/settings` | `pages/settings/*`, `apis/settings.py`, `services/settings_service.py`, `tests/test_settings.py` | `query_one`, `execute`, `UserSettings`, `DEFAULT_SETTINGS`, `VALID_*` | Đọc/lưu/reset bảng `settings` theo `user_id`, đổi Sáng/Tối & Web Audio. |

---

## Chặng 2: Code Backend (`apis/` + `services/` + `core/`)

### A. Đọc đầu vào & trả lỗi chuẩn trong `apis/<tên>.py`
*(Tiền tố `/api` đã gắn sẵn ở `apis/__init__.py`, ví dụ `@settings_api_bp.get("/settings")` chính là `GET /api/settings`.)*

```python
mode = request.args.get("mode", default="ALL", type=str)    # Đọc ?mode=CLASSIC
payload = request.get_json(silent=True) or {}               # Đọc JSON body (không crash khi rỗng)
if not payload.get("username"):
    return jsonify({"error": "Thiếu tên người chơi."}), 400 # Trả lỗi chuẩn (400 / 404)
return jsonify({"ok": True, "data": result})                # Thành công -> HTTP 200
```

### B. Đọc/ghi MySQL: 3 hàm `core/db.py` + 4 Entity `@dataclass` trong `core/models.py`

4 bảng trong `snake_pyfive` (liên kết logic bằng `user_id`, **không đặt khóa ngoại `FOREIGN KEY`**):
- **`users`** (`User`): `id` (PK), `username` (UNIQUE), `created_at` *(seed sẵn `id=1, 'Player1'`)*
- **`highscores`** (`HighScore`): `id`, `user_id` (IDX), `player_name`, `score`, `snake_length`, `duration_sec`, `mode`, `difficulty`, `played_at`
- **`settings`** (`UserSettings`): `id`, `user_id` (UNIQUE), `theme`, `grid_size`, `show_grid`, `sound_on`, `updated_at` *(seed sẵn `user_id=1`)*
- **`maps`** (`GameMap`): `id` (PK), `name`, `grid_size`, `obstacles_json` *(JSON tọa độ `[[x,y], ...]`)*

| Hàm (`core/db.py`) | Trả về | Cách gọi (bắt buộc dùng `%s`; 1 tham số nhớ có dấu phẩy `(x,)`) |
| --- | --- | --- |
| `query_all(sql, params=())` | `list[dict]` | `rows = query_all("SELECT id, name, grid_size FROM maps ORDER BY id ASC")` |
| `query_one(sql, params=())` | `dict \| None` | `row = query_one("SELECT * FROM settings WHERE user_id = %s", (user_id,))` |
| `execute(sql, params=())` | `int` | `INSERT` (trả ID mới) / `UPDATE` / `DELETE` (trả số dòng đổi), tự commit & rollback. |

**Lợi ích của `core/models.py` (`from_row` + `to_dict`):** Tự động đổi `0/1 -> bool`, format `DATETIME -> chuỗi`, và tự `json.loads(obstacles_json)`!

```python
# 1) Lưu điểm + tính rank (services/score_service.py)
item = HighScore.from_row(session_summary)
new_id = execute(
    "INSERT INTO highscores (user_id, player_name, score, snake_length, duration_sec, mode, difficulty) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
    item.to_insert_params(),
)
row = query_one(
    "SELECT COUNT(*) + 1 AS rk FROM highscores WHERE mode = %s AND difficulty = %s "
    "AND (score > %s OR (score = %s AND duration_sec < %s))",
    (item.mode, item.difficulty, item.score, item.score, item.duration_sec),
)

# 2) Đọc/lưu settings theo user_id (services/settings_service.py)
row = query_one("SELECT * FROM settings WHERE user_id = %s", (user_id,))
cfg = UserSettings.from_row(row) if row else UserSettings.default(user_id)
execute(
    "INSERT INTO settings (user_id, theme, grid_size, show_grid, sound_on) "
    "VALUES (%s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE "
    "theme=VALUES(theme), grid_size=VALUES(grid_size), show_grid=VALUES(show_grid), sound_on=VALUES(sound_on)",
    cfg.to_upsert_params(),
)

# 3) Đọc bản đồ vật cản (tự parse obstacles_json -> list[[x, y]])
game_map = GameMap.from_row(row)
obstacles = game_map.obstacles
```

### C. Gọi Service & Luật rắn (`services/`, `session_manager`, `GameEngine`)

| Lời gọi hàm | Trả về | Dùng khi nào |
| --- | --- | --- |
| `get_or_create_user(raw_name)` *(services/user_service)* | `{"id", "username"}` | Tìm user theo tên; chưa có tự tạo mới (không mật khẩu). |
| `session_manager.create_session(...)` | `GameEngine` | Tạo ván mới trong RAM (`player_name`, `user_id`, `mode`, `difficulty`, `grid_size`, `obstacles`). |
| `session_manager.get_session(sid)` / `delete_session(sid)` | `GameEngine \| None` / `bool` | Lấy ván theo `session_id` (trả 404 nếu `None`) hoặc hủy khi thoát. |
| `engine.start()` / `pause()` / `resume()` / `queue_direction(dir)` | `dict` / `bool` | Đổi trạng thái `READY -> PLAYING <-> PAUSED` và xếp hàng đợi tối đa 2 phím (tự chặn ngược 180°). |
| `engine.tick()` & `engine.get_summary()` | `dict` | `tick()` tiến 1 ô + trả JSON vẽ Canvas (`snake[0]` là đầu rắn); khi `GAME_OVER` gọi `save_score(engine.get_summary())`. |

---

## Chặng 3: Code Frontend (Gom gọn toàn bộ trong `pages/<tên>/`)

Không cài Node.js, không có thư mục `templates/` hay `static/` rời — mọi file `routes.py`, `*.html`, `*.css`, `*.js` của màn hình đều nằm chung trong `pages/<tên>/`:

1. **HTML (`pages/<tên>/*.html`)**: kế thừa `{% extends "base.html" %}` và nạp CSS/JS bằng `url_for('static', filename='<tên>/ten_file.css')` *(Flask tự phục vụ từ `pages/` và chặn truy cập trực tiếp file `.py`/`.html`)*.
2. **CSS (`pages/<tên>/*.css`)**: dùng biến màu từ `pages/main.css` (`var(--bg-page)`, `var(--bg-surface)`, `var(--border-color)`, `var(--text-primary)`, `var(--accent)`) và class sẵn `.card`, `.btn`, `.btn-primary`.
3. **JS (`pages/<tên>/*.js`)**: gọi `await PyfiveApi.get/post/put/del(...)` (nạp sẵn từ `pages/api.js`) bọc `try / catch`.

**Quy ước nối 4 màn hình:**
- `localStorage`: `pyfive_user_id`, `pyfive_username`, `pyfive_theme`
- Lobby -> Play: `/play?user_id=...&player_name=...&mode=...&difficulty=...&map_id=...`
- Game Over -> Bảng xếp hạng: `/leaderboard?highlight=<score_id>`

---

## Chặng 4: Kiểm thử, 5 lỗi hay gặp & Đẩy nhánh Git

```powershell
# 1. Chạy unit test (viết test trong tests/test_<ten>.py)
.\.venv\Scripts\pytest.exe -v

# 2. Kiểm tra chỉ sửa đúng file thuộc phần mình
git status

# 3. Commit & push nhánh riêng, sau đó mở Pull Request vào main
git add .
git commit -m "feat(<tinh-nang>): hoan thien ..."
git push -u origin feat/<tinh-nang>
```

**5 lỗi hay gặp & cách sửa trong 1 dòng:**
| Triệu chứng lỗi | Cách sửa ngay |
| --- | --- |
| `TypeError` khi gọi `query_one` 1 biến | Thêm dấu phẩy cuối tuple: `(user_id,)` thay vì `(user_id)`. |
| `Access denied` / `Unknown database` | Copy `.env.example` -> `.env` điền mật khẩu; chạy `mysql -u root -p < sql/schema.sql`. |
| `datetime is not JSON serializable` | Dùng `HighScore.from_row(row).to_dict()` (hoặc `User`/`UserSettings`) là tự format chuỗi. |
| PowerShell chặn `activate` | Gọi thẳng `.\.venv\Scripts\python.exe main.py`, không cần `activate`. |
| Bấm mũi tên / Space bị cuộn trang | Gọi `e.preventDefault()` trong `keydown` ở `pages/gameplay/game_client.js`. |
