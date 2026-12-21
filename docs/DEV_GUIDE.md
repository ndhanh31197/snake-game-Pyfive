# Hành trình 4 bước để code xong 1 Feature — Snake Pyfive

> **Mẹo:** Mở [`docs/DEV_GUIDE.html`](DEV_GUIDE.html) bằng Chrome/Edge để xem bản trực quan có animation luồng chạy và mô phỏng sống `engine.tick()`, hoặc xem bản PDF in sẵn tại [`docs/Pyfive_Dev_Guide.pdf`](Pyfive_Dev_Guide.pdf).

Khung `features/*` hiện chỉ trả **dữ liệu giả (mock)** và đã **import sẵn** mọi hàm `core/` bạn cần. Bạn không cần đọc code bên trong `core/` — chỉ cần đi lần lượt **4 chặng dưới đây**.

---

## Chặng 1: Hiểu luồng chạy & xác định đúng file của bạn

Mọi tính năng đều chạy theo đúng 1 đường thẳng:

```text
Trình duyệt (HTML + JS gọi PyfiveApi)
  -> Blueprint của bạn (features/<tên>/routes.py — đã đăng ký sẵn ở app/__init__.py)
    -> Hàm Core đã import sẵn (core/db.py, core/user_service.py, core/session_manager.py)
      -> MySQL (4 bảng, không FK cứng) hoặc RAM (GameEngine)
```

| Thành viên / Nhánh | File bạn sửa (không sửa file người khác) | Hàm Core đã import sẵn | Mục tiêu cần hoàn thiện |
| --- | --- | --- | --- |
| **Hồng Hạnh**<br/>`feat/lobby` | `features/lobby/routes.py`, `templates/home.html`, `home.js`, `home.css` | `get_or_create_user`, `query_all` | Thay mock ở `POST /api/users` & `GET /api/maps`; form nhập tên, chọn chế độ/bản đồ + Top 5. |
| **Thanh Hải**<br/>`feat/gameplay` | `features/gameplay/routes.py`, `templates/play.html`, `canvas.js`, `game_client.js` | `session_manager`, `query_one`, `get_or_create_user`, `save_score` | Viết 5 API `/api/game/*`, vẽ Canvas + điều khiển phím + 2 overlay Pause / Game Over. |
| **Đức Hạnh**<br/>`feat/leaderboard` | `features/leaderboard/*`, `templates/leaderboard.html`, `leaderboard.js` | `query_all`, `query_one`, `execute`, `session_manager` | Viết `save_score()` (lưu kèm `user_id`), lọc `GET /api/scores` + bảng Top 20. |
| **Trần Hòa**<br/>`feat/settings` | `features/settings/*`, `templates/settings.html`, `settings.js`, `sound.js` | `query_one`, `execute`, `DEFAULT_SETTINGS`, `VALID_*` | Đọc/lưu/reset bảng `settings` theo `user_id`, đổi Sáng/Tối & Web Audio. |

---

## Chặng 2: Code Backend (Route -> Gọi Core -> Query MySQL)

### A. Đọc đầu vào & trả lỗi chuẩn trong `routes.py`
```python
mode = request.args.get("mode", default="ALL", type=str)    # Đọc ?mode=CLASSIC
payload = request.get_json(silent=True) or {}               # Đọc JSON body (không crash khi rỗng)
if not payload.get("username"):
    return jsonify({"error": "Thiếu tên người chơi."}), 400 # Trả lỗi chuẩn (400 / 404)
return jsonify({"ok": True, "data": result})                # Thành công -> HTTP 200
```

### B. Đọc/ghi MySQL: 3 hàm của `core/db.py` trên 4 bảng

4 bảng trong `snake_pyfive` (liên kết logic bằng `user_id`, **không đặt khóa ngoại `FOREIGN KEY`**):
- **`users`**: `id` (PK), `username` (UNIQUE), `created_at` *(seed sẵn `id=1, 'Player1'`)*
- **`highscores`**: `id` (PK), `user_id` (IDX), `player_name`, `score`, `snake_length`, `duration_sec`, `mode`, `difficulty`, `played_at`
- **`settings`**: `id` (PK), `user_id` (UNIQUE), `theme`, `grid_size`, `show_grid`, `sound_on`, `updated_at` *(seed sẵn `user_id=1`)*
- **`maps`**: `id` (PK), `name`, `grid_size`, `obstacles_json` *(JSON tọa độ `[[x,y], ...]`)*

| Hàm (`core/db.py`) | Trả về | Cách gọi (bắt buộc dùng `%s`; 1 tham số nhớ có dấu phẩy `(x,)`) |
| --- | --- | --- |
| `query_all(sql, params=())` | `list[dict]` | `query_all("SELECT id, name FROM maps ORDER BY id ASC")` |
| `query_one(sql, params=())` | `dict \| None` | `query_one("SELECT * FROM settings WHERE user_id = %s", (user_id,))` |
| `execute(sql, params=())` | `int` | `INSERT` (trả ID mới) / `UPDATE` / `DELETE` (trả số dòng đổi), tự commit & rollback. |

**Mẫu 1 — Lưu điểm & tính thứ hạng `rank` (`score_service.py`):**
```python
new_id = execute(
    "INSERT INTO highscores (user_id, player_name, score, snake_length, duration_sec, mode, difficulty) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
    (s["user_id"], s["player_name"], s["score"], s["snake_length"], s["duration_sec"], s["mode"], s["difficulty"]),
)
row = query_one(
    "SELECT COUNT(*) + 1 AS rk FROM highscores WHERE mode = %s AND difficulty = %s "
    "AND (score > %s OR (score = %s AND duration_sec < %s))",
    (s["mode"], s["difficulty"], s["score"], s["score"], s["duration_sec"]),
)
rank = int(row["rk"]) if row else 1
```

**Mẫu 2 — Lưu cấu hình theo `user_id` (`UPSERT`) & đọc JSON `obstacles_json`:**
```python
execute(
    "INSERT INTO settings (user_id, theme, grid_size, show_grid, sound_on) "
    "VALUES (%s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE "
    "theme = VALUES(theme), grid_size = VALUES(grid_size), "
    "show_grid = VALUES(show_grid), sound_on = VALUES(sound_on)",
    (user_id, theme, grid_size, show_grid, sound_on),
)

raw = row["obstacles_json"]
obstacles = json.loads(raw) if isinstance(raw, str) else list(raw)
```

### C. Gọi hàm người chơi & luật rắn (`user_service`, `session_manager`, `GameEngine`)

| Lời gọi hàm | Trả về | Dùng khi nào |
| --- | --- | --- |
| `get_or_create_user(raw_name)` | `{"id", "username"}` | Tìm user theo tên; chưa có tự tạo mới (không mật khẩu). |
| `session_manager.create_session(...)` | `GameEngine` | Tạo ván mới trong RAM (`player_name`, `user_id`, `mode`, `difficulty`, `grid_size`, `obstacles`). |
| `session_manager.get_session(sid)` / `delete_session(sid)` | `GameEngine \| None` / `bool` | Lấy ván theo `session_id` (trả 404 nếu `None`) hoặc hủy khi thoát. |
| `engine.start()` / `pause()` / `resume()` / `queue_direction(dir)` | `dict` / `bool` | Đổi trạng thái `READY -> PLAYING <-> PAUSED` và xếp hàng đợi tối đa 2 phím (tự chặn ngược 180°). |
| `engine.tick()` & `engine.get_summary()` | `dict` | `tick()` tiến 1 ô + trả JSON vẽ Canvas (`snake[0]` là đầu rắn); khi `GAME_OVER` truyền `engine.get_summary()` vào `save_score()`. |

---

## Chặng 3: Code Frontend (HTML + CSS Sáng/Tối + Gọi API)

1. **HTML (`templates/<ten>.html`)**: kế thừa `{% extends "base.html" %}` và điền 4 block `title`, `extra_css`, `content`, `extra_js`.
2. **CSS (`static/css/<ten>.css`)**: dùng biến màu từ `main.css` (`var(--bg-page)`, `var(--bg-surface)`, `var(--border-color)`, `var(--text-primary)`, `var(--accent)`) và class sẵn `.card`, `.btn`, `.btn-primary` để tự ăn theo giao diện Sáng/Tối.
3. **JS (`static/js/<ten>.js`)**: gọi `await PyfiveApi.get/post/put/del(...)` bọc `try / catch`:

```javascript
document.addEventListener("DOMContentLoaded", async () => {
  const userId = localStorage.getItem("pyfive_user_id") || "1";
  try {
    const cfg = await PyfiveApi.get("/api/settings?user_id=" + userId);
    console.log(cfg);
  } catch (err) {
    alert("Lỗi (" + err.status + "): " + err.message);
  }
});
```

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
| `datetime is not JSON serializable` | Đổi ngày giờ bằng `.strftime("%Y-%m-%d %H:%M:%S")` trước khi `jsonify`. |
| PowerShell chặn `activate` | Gọi thẳng `.\.venv\Scripts\python.exe main.py`, không cần `activate`. |
| Bấm mũi tên / Space bị cuộn trang | Gọi `e.preventDefault()` trong `keydown` ở `game_client.js`. |
