(function () {
  const form = document.getElementById("settings-form");
  const fields = document.getElementById("settings-fields");
  const status = document.getElementById("settings-status");
  const retry = document.getElementById("settings-retry");
  const theme = document.getElementById("theme");
  const gridSize = document.getElementById("grid-size");
  const showGrid = document.getElementById("show-grid");
  const soundOn = document.getElementById("sound-on");
  const preview = document.getElementById("sound-preview");
  const reset = document.getElementById("settings-reset");
  const defaults = { theme: "light", grid_size: 20, show_grid: true, sound_on: true };
  let userId = 1;

  try {
    const stored = localStorage.getItem("pyfive_user_id");
    if (stored && /^\d{1,10}$/.test(stored) && Number(stored) > 0 && Number(stored) <= 2147483647) {
      userId = Number(stored);
    }
  } catch (_error) {
    // localStorage có thể bị trình duyệt chặn.
  }
  const pendingKey = "pyfive_settings_pending_" + userId;

  function valid(settings) {
    return settings && ["light", "dark"].includes(settings.theme)
      && [15, 20, 25].includes(settings.grid_size)
      && typeof settings.show_grid === "boolean" && typeof settings.sound_on === "boolean";
  }

  function readPending() {
    try {
      const settings = JSON.parse(localStorage.getItem(pendingKey));
      return valid(settings) ? settings : null;
    } catch (_error) {
      return null;
    }
  }

  function storePending(settings) {
    try {
      localStorage.setItem(pendingKey, JSON.stringify(settings));
      return true;
    } catch (_error) {
      return false;
    }
  }

  function clearPending() {
    try {
      localStorage.removeItem(pendingKey);
    } catch (_error) {
      // Cài đặt đã được lưu trên máy chủ.
    }
  }

  function message(text, error = false) {
    status.textContent = text;
    status.classList.toggle("is-error", error);
  }

  function apply(settings) {
    theme.value = settings.theme;
    gridSize.value = String(settings.grid_size);
    showGrid.checked = settings.show_grid;
    soundOn.checked = settings.sound_on;
    preview.disabled = !soundOn.checked;
    if (window.PyfiveSound) window.PyfiveSound.setEnabled(settings.sound_on);
    document.documentElement.setAttribute("data-theme", settings.theme);
    try {
      localStorage.setItem("pyfive_theme", settings.theme);
    } catch (_error) {
      // Giao diện vẫn dùng được khi localStorage bị chặn.
    }
  }

  function rememberSound(settings) {
    if (window.PyfiveSound) window.PyfiveSound.remember(userId, settings.sound_on);
  }

  function readForm() {
    return {
      user_id: userId,
      theme: theme.value,
      grid_size: Number(gridSize.value),
      show_grid: showGrid.checked,
      sound_on: soundOn.checked,
    };
  }

  async function request(operation) {
    let timer;
    try {
      return await Promise.race([
        Promise.resolve().then(operation),
        new Promise((_, reject) => {
          timer = setTimeout(() => reject(new Error("Hết thời gian chờ kết nối.")), 8000);
        }),
      ]);
    } finally {
      clearTimeout(timer);
    }
  }

  function connectionError(error) {
    return !error.status || error.status >= 500;
  }

  function saveLocally(settings) {
    if (!storePending(settings)) {
      message("Không thể lưu trên máy chủ hoặc trình duyệt. Hãy kiểm tra kết nối.", true);
      return;
    }
    apply(settings);
    message("Không thể kết nối máy chủ. Đã lưu trên trình duyệt; nhấn Lưu để đồng bộ.", true);
  }

  async function load() {
    fields.disabled = true;
    retry.hidden = true;
    message("Đang tải cài đặt…");
    const pending = readPending();
    try {
      const settings = await request(() => window.PyfiveApi.get("/api/settings?user_id=" + userId));
      if (!valid(settings)) throw new Error("Dữ liệu cài đặt không hợp lệ.");
      rememberSound(settings);
      apply(pending || settings);
      message(pending ? "Có cài đặt trên trình duyệt. Nhấn Lưu để đồng bộ." : "Đã tải cài đặt.");
    } catch (_error) {
      apply(pending || defaults);
      message("Không thể tải từ máy chủ. Bạn vẫn có thể chỉnh và lưu trên trình duyệt.", true);
      retry.hidden = false;
    } finally {
      fields.disabled = false;
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = readForm();
    fields.disabled = true;
    message("Đang lưu cài đặt…");
    try {
      const result = await request(() => window.PyfiveApi.put("/api/settings", data));
      const settings = result.settings;
      if (!valid(settings)) throw new Error("Dữ liệu cài đặt không hợp lệ.");
      clearPending();
      rememberSound(settings);
      apply(settings);
      retry.hidden = true;
      message("Đã lưu cài đặt.");
    } catch (error) {
      if (connectionError(error)) saveLocally(data);
      else message(error.message || "Không thể lưu cài đặt.", true);
    } finally {
      fields.disabled = false;
    }
  });

  reset.addEventListener("click", async () => {
    if (!window.confirm("Bạn muốn khôi phục tất cả cài đặt mặc định?")) return;
    fields.disabled = true;
    message("Đang khôi phục cài đặt…");
    try {
      const settings = await request(() => window.PyfiveApi.post("/api/settings/reset", { user_id: userId }));
      if (!valid(settings)) throw new Error("Dữ liệu cài đặt không hợp lệ.");
      clearPending();
      rememberSound(settings);
      apply(settings);
      retry.hidden = true;
      message("Đã khôi phục cài đặt mặc định.");
    } catch (error) {
      if (connectionError(error)) saveLocally({ user_id: userId, ...defaults });
      else message(error.message || "Không thể khôi phục cài đặt.", true);
    } finally {
      fields.disabled = false;
    }
  });

  soundOn.addEventListener("change", () => {
    if (window.PyfiveSound) window.PyfiveSound.setEnabled(soundOn.checked);
    preview.disabled = !soundOn.checked;
  });
  theme.addEventListener("change", () => {
    document.documentElement.setAttribute("data-theme-preview", "true");
    document.documentElement.setAttribute("data-theme", theme.value);
  });
  preview.addEventListener("click", async () => {
    if (!window.PyfiveSound || !(await window.PyfiveSound.play("PREVIEW"))) {
      message("Trình duyệt không thể phát âm thanh lúc này.", true);
    }
  });
  retry.addEventListener("click", load);
  void load();
})();
