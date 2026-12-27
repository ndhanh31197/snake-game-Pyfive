# Tích hợp cài đặt vào trang chơi

Trang `/settings` lưu cấu hình theo `user_id` qua `/api/settings`. GET và
POST reset trả trực tiếp các trường `user_id`, `theme`, `grid_size`,
`show_grid`, `sound_on`. PUT trả `{"ok": true, "settings": {...}}`.

Khi máy chủ không kết nối được, người chơi vẫn có thể chỉnh và lưu trên trình duyệt.
Trang hiển thị thông báo lưu cục bộ. Khi kết nối trở lại, nhấn **Lưu cài đặt** để
đồng bộ với MySQL. Cấu hình chờ đồng bộ nằm trong
`localStorage["pyfive_settings_pending_<user_id>"]`. Nếu trình duyệt chặn lưu trữ,
trang sẽ báo lỗi và giữ các lựa chọn đang nhập.

Thư viện `sound.js` được nạp một lần trong `base.html` và tự đọc lựa chọn
âm thanh theo người chơi. Khi trang chơi đổi người dùng, tải lại lựa chọn
với `userId` mới:

```javascript
await window.PyfiveSound.loadSettings(userId);
```

Khi xử lý trạng thái trả về từ API game, chuyển các sự kiện sang âm thanh:

```javascript
for (const type of state.events || []) {
  window.dispatchEvent(new CustomEvent("pyfive:game-event", { detail: { type } }));
}
```

Mô-đun xử lý `ATE_FOOD` và `GAME_OVER`, đồng thời mở Web Audio khi người chơi
thao tác. Nếu cần, có thể gọi `PyfiveSound.unlock()` trong thao tác bắt đầu ván.

Trang chơi nên ưu tiên cấu hình chờ đồng bộ trong localStorage, sau đó đọc
`PyfiveApi.get("/api/settings?user_id=" + userId)` để áp dụng `grid_size` và
`show_grid` khi tạo và vẽ bàn chơi. Với bản đồ có
kích thước cố định, cần thống nhất kích thước với phía gameplay trước khi tạo ván.

## Kiểm thử nghiệm thu

```powershell
.\.venv\Scripts\python.exe -m pip install -r tests/requirements-browser.txt
.\.venv\Scripts\python.exe -m pytest tests/test_settings_acceptance.py tests/test_settings_browser.py -v
```

Test trình duyệt dùng Chrome hoặc Edge đã cài. Có thể đặt
`PYFIVE_BROWSER_PATH` để chọn đường dẫn trình duyệt. Nếu dùng Chromium của Playwright,
chạy `python -m playwright install chromium` trước. Các test dùng cơ sở dữ liệu
tạm và mô phỏng mất kết nối MySQL.
