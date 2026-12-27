/* Hiệu ứng Web Audio dùng chung. Trang chơi có thể nạp file này, gọi
 * PyfiveSound.loadSettings(userId), rồi phát sự kiện "pyfive:game-event"
 * với detail: { type: "ATE_FOOD" } hoặc { type: "GAME_OVER" }.
 */
(function (global) {
  let enabled = true;
  let context;
  let revision = 0;

  function setEnabled(value) {
    enabled = Boolean(value);
    revision += 1;
  }

  function remember(userId, value) {
    if (typeof value !== "boolean") return;
    try {
      global.localStorage.setItem("pyfive_sound_cached_" + (userId || 1), String(value));
    } catch (_error) {
      // Trình duyệt có thể chặn lưu trữ.
    }
  }

  function cachedSound(userId) {
    try {
      const value = global.localStorage.getItem("pyfive_sound_cached_" + (userId || 1));
      if (value === "true" || value === "false") return value === "true";
    } catch (_error) {
      // Dùng mặc định nếu không đọc được lưu trữ.
    }
    return true;
  }

  async function loadSettings(userId) {
    const current = ++revision;
    try {
      const pending = JSON.parse(global.localStorage.getItem("pyfive_settings_pending_" + (userId || 1)));
      if (pending && typeof pending.sound_on === "boolean") {
        enabled = pending.sound_on;
        return;
      }
    } catch (_error) {
      // Tiếp tục đọc từ máy chủ nếu không dùng được localStorage.
    }
    if (!global.PyfiveApi) return;
    try {
      const settings = await global.PyfiveApi.get(
        "/api/settings?user_id=" + encodeURIComponent(userId || 1)
      );
      if (current === revision && typeof settings.sound_on === "boolean") {
        enabled = settings.sound_on;
        remember(userId, enabled);
      }
    } catch (_error) {
      if (current === revision) enabled = cachedSound(userId);
    }
  }

  async function unlock() {
    if (!enabled) return false;
    const AudioContext = global.AudioContext || global.webkitAudioContext;
    if (!AudioContext) return false;
    try {
      if (!context) context = new AudioContext();
      if (context.state === "suspended") await context.resume();
      return context.state === "running";
    } catch (_error) {
      return false;
    }
  }

  async function play(type) {
    if (!enabled) return false;
    const notes = {
      ATE_FOOD: [[660, 0, 0.09], [880, 0.08, 0.12]],
      GAME_OVER: [[330, 0, 0.18], [247, 0.17, 0.19], [165, 0.35, 0.26]],
      BUTTON: [[440, 0, 0.06]],
      PREVIEW: [[523, 0, 0.12], [659, 0.12, 0.12], [784, 0.24, 0.18]],
    }[type];
    if (!notes || !(await unlock()) || !enabled) return false;
    try {
      const start = context.currentTime + 0.01;
      for (const [frequency, offset, duration] of notes) {
        const oscillator = context.createOscillator();
        const gain = context.createGain();
        const time = start + offset;
        oscillator.type = "sine";
        oscillator.frequency.value = frequency;
        gain.gain.setValueAtTime(0.001, time);
        gain.gain.exponentialRampToValueAtTime(0.12, time + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.001, time + duration);
        oscillator.connect(gain);
        gain.connect(context.destination);
        oscillator.start(time);
        oscillator.stop(time + duration);
        oscillator.onended = () => { oscillator.disconnect(); gain.disconnect(); };
      }
      return true;
    } catch (_error) {
      return false;
    }
  }

  global.PyfiveSound = { setEnabled, remember, loadSettings, unlock, play };
  // Trình duyệt thường yêu cầu thao tác của người dùng trước khi phát âm thanh.
  global.addEventListener("pointerdown", () => { void unlock(); });
  global.addEventListener("keydown", () => { void unlock(); });
  global.addEventListener("click", (event) => {
    const button = event.target && event.target.closest && event.target.closest("button");
    if (button && !button.disabled && button.id !== "sound-preview") void play("BUTTON");
  });
  global.addEventListener("pyfive:game-event", (event) => {
    if (event.detail) void play(event.detail.type);
  });
})(window);
