"""Kiểm thử trình duyệt thật cho cài đặt. Cài bằng tests/requirements-browser.txt."""

import os
from pathlib import Path
import re
from threading import Thread

import pytest
import pymysql
from werkzeug.serving import make_server

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="session")
def browser():
    candidates = [
        os.environ.get("PYFIVE_BROWSER_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    executable = next((path for path in candidates if path and Path(path).is_file()), None)
    with playwright.sync_playwright() as driver:
        options = {"headless": True}
        if executable:
            options["executable_path"] = executable
        instance = driver.chromium.launch(**options)
        yield instance
        instance.close()


@pytest.fixture
def server(settings_app):
    http = make_server("127.0.0.1", 0, settings_app, threaded=True)
    thread = Thread(target=http.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{http.server_port}"
    http.shutdown()
    thread.join()
    http.server_close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    context.add_init_script("localStorage.setItem('pyfive_user_id', '42')")
    tab = context.new_page()
    tab.set_default_timeout(5000)
    yield tab
    context.close()


def test_controls_save_and_survive_reload(page, server):
    page.goto(server + "/settings")
    theme = page.get_by_label("Giao diện")
    grid = page.get_by_label("Kích thước bàn chơi")
    show_grid = page.get_by_label("Hiển thị đường lưới")
    sound = page.get_by_label("Bật hiệu ứng âm thanh")
    playwright.expect(theme).to_be_enabled()
    theme.select_option("dark")
    grid.select_option("25")
    show_grid.uncheck()
    sound.uncheck()
    playwright.expect(page.get_by_role("button", name="Nghe thử âm thanh")).to_be_disabled()
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text(re.compile("đã lưu|lưu thành công", re.I))
    page.reload()
    playwright.expect(theme).to_have_value("dark")
    playwright.expect(grid).to_have_value("25")
    playwright.expect(show_grid).not_to_be_checked()
    playwright.expect(sound).not_to_be_checked()
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "dark")


def test_reset_restores_defaults(page, server):
    page.goto(server + "/settings")
    page.get_by_label("Giao diện").select_option("dark")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text(re.compile("đã lưu|lưu thành công", re.I))
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Khôi phục mặc định").click()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("light")
    playwright.expect(page.get_by_label("Kích thước bàn chơi")).to_have_value("20")
    playwright.expect(page.get_by_label("Hiển thị đường lưới")).to_be_checked()
    playwright.expect(page.get_by_label("Bật hiệu ứng âm thanh")).to_be_checked()
    page.reload()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("light")


def test_database_failure_does_not_lock_controls_or_discard_edits(page, server, monkeypatch):
    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.goto(server + "/settings")
    theme = page.get_by_label("Giao diện")
    playwright.expect(theme).to_be_enabled()
    playwright.expect(page.get_by_role("status")).to_contain_text(re.compile("không thể|lỗi|thất bại", re.I))
    theme.select_option("dark")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text(re.compile("không thể|lỗi|thất bại", re.I))
    playwright.expect(theme).to_have_value("dark")
    playwright.expect(theme).to_be_enabled()


def test_offline_save_survives_reload_and_can_sync(page, server, settings_client, monkeypatch):
    connected = pymysql.connect

    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.goto(server + "/settings")
    page.get_by_label("Giao diện").select_option("dark")
    page.get_by_label("Kích thước bàn chơi").select_option("25")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("trình duyệt")
    page.reload()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("dark")
    playwright.expect(page.get_by_label("Kích thước bàn chơi")).to_have_value("25")

    monkeypatch.setattr(pymysql, "connect", connected)
    page.reload()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("dark")
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text(re.compile("đã lưu|lưu thành công", re.I))
    saved = settings_client.get("/api/settings?user_id=42").get_json()
    assert saved["theme"] == "dark"
    assert saved["grid_size"] == 25


def test_offline_reset_restores_defaults_after_reload(page, server, monkeypatch):
    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.goto(server + "/settings")
    page.get_by_label("Giao diện").select_option("dark")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("trình duyệt")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Khôi phục mặc định").click()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("light")
    page.reload()
    playwright.expect(page.get_by_label("Giao diện")).to_have_value("light")
    playwright.expect(page.get_by_label("Kích thước bàn chơi")).to_have_value("20")


def test_game_sound_respects_offline_preference(page, server, monkeypatch):
    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.add_init_script("""
      window.AudioContext = class {
        constructor() { this.state = "running"; this.currentTime = 0; this.destination = {}; }
        createOscillator() { return { frequency: {}, connect() {}, disconnect() {}, start() {}, stop() {} }; }
        createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {}, disconnect() {} }; }
      };
    """)
    page.goto(server + "/settings")
    page.get_by_label("Bật hiệu ứng âm thanh").uncheck()
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("trình duyệt")
    played = page.evaluate("""async () => {
      PyfiveSound.setEnabled(true);
      await PyfiveSound.loadSettings(42);
      return await PyfiveSound.play("ATE_FOOD");
    }""")
    assert played is False


def test_theme_changes_immediately_before_saving(page, server):
    page.goto(server + "/settings")
    theme = page.get_by_label("Giao diện")
    theme.select_option("dark")
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    theme.select_option("light")
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "light")


def test_late_shared_theme_response_does_not_override_user_choice(page, server):
    pending = []
    defaults = {"user_id": 42, "theme": "light", "grid_size": 20, "show_grid": True, "sound_on": True}

    def intercept(route):
        if not pending:
            pending.append(route)
        else:
            route.fulfill(json=defaults)

    page.route("**/api/settings?*", intercept)
    page.goto(server + "/settings")
    playwright.expect(page.get_by_role("status")).to_contain_text("Đã tải")
    page.get_by_label("Giao diện").select_option("dark")
    assert pending
    pending[0].fulfill(json=defaults)
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "dark")


def test_settings_and_rules_use_two_columns_on_desktop_and_stack_on_mobile(page, server):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(server + "/settings")
    settings = page.get_by_role("region", name="Tùy chỉnh trò chơi")
    rules = page.get_by_role("region", name=re.compile("Luật chơi"))
    a, b = settings.bounding_box(), rules.bounding_box()
    assert a and b
    assert b["x"] >= a["x"] + a["width"] - 1
    assert abs(a["y"] - b["y"]) < 10

    page.set_viewport_size({"width": 375, "height": 800})
    a, b = settings.bounding_box(), rules.bounding_box()
    assert a and b
    assert b["y"] >= a["y"] + a["height"] - 1
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def test_rules_explain_scoring_obstacles_and_keyboard_shortcuts(page, server):
    page.goto(server + "/settings")
    rules = page.get_by_role("region", name=re.compile("Luật chơi"))
    for expression in (
        r"Mồi đỏ", r"\+10", r"Mồi vàng", r"\+30", r"5 giây", r"Vật cản",
        r"W\s*/\s*A\s*/\s*S\s*/\s*D", r"mũi tên", r"Space", r"\bR\b",
    ):
        playwright.expect(rules).to_contain_text(re.compile(expression, re.I))


def test_button_and_game_events_produce_sound_only_when_enabled(page, server):
    page.add_init_script("""
      window.testToneCount = 0;
      window.AudioContext = class {
        constructor() { this.state = "running"; this.currentTime = 0; this.destination = {}; }
        createOscillator() {
          return { frequency: {}, connect() {}, disconnect() {},
            start() { window.testToneCount++; }, stop() {} };
        }
        createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {}, disconnect() {} }; }
      };
    """)
    page.goto(server + "/settings")
    playwright.expect(page.get_by_role("status")).to_contain_text("Đã tải")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("Đã lưu")
    page.wait_for_function("window.testToneCount > 0")
    for event in ("ATE_FOOD", "GAME_OVER"):
        before = page.evaluate("window.testToneCount")
        page.evaluate("(type) => window.dispatchEvent(new CustomEvent('pyfive:game-event', {detail: {type}}))", event)
        page.wait_for_function("(before) => window.testToneCount > before", arg=before)
    page.get_by_label("Bật hiệu ứng âm thanh").uncheck()
    before = page.evaluate("window.testToneCount")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("Đã lưu")
    page.evaluate("window.dispatchEvent(new CustomEvent('pyfive:game-event', {detail: {type: 'ATE_FOOD'}}))")
    assert page.evaluate("window.testToneCount") == before


def test_shared_navigation_pages_have_button_sound(page, server):
    page.add_init_script("""
      window.testToneCount = 0;
      window.AudioContext = class {
        constructor() { this.state = "running"; this.currentTime = 0; this.destination = {}; }
        createOscillator() {
          return { frequency: {}, connect() {}, disconnect() {},
            start() { window.testToneCount++; }, stop() {} };
        }
        createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {}, disconnect() {} }; }
      };
    """)
    page.goto(server + "/", wait_until="networkidle")
    # Chặn gửi biểu mẫu để kiểm tra âm thanh của nút trên cùng một trang.
    page.locator("#startButton").evaluate("(button) => button.addEventListener('click', e => e.preventDefault(), {once: true})")
    page.locator("#startButton").click()
    page.wait_for_function("window.testToneCount > 0")


def test_shared_button_sound_uses_default_and_remembers_muted_when_offline(page, server, settings_client, monkeypatch):
    page.add_init_script("""
      window.testToneCount = 0;
      window.AudioContext = class {
        constructor() { this.state = "running"; this.currentTime = 0; this.destination = {}; }
        createOscillator() {
          return { frequency: {}, connect() {}, disconnect() {},
            start() { window.testToneCount++; }, stop() {} };
        }
        createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
          connect() {}, disconnect() {} }; }
      };
    """)
    connected = pymysql.connect

    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.goto(server + "/", wait_until="networkidle")
    page.locator("#startButton").evaluate("(button) => button.addEventListener('click', e => e.preventDefault(), {once: true})")
    page.locator("#startButton").click()
    page.wait_for_function("window.testToneCount > 0")

    monkeypatch.setattr(pymysql, "connect", connected)
    settings_client.put("/api/settings", json={"user_id": 42, "sound_on": False})
    page.reload(wait_until="networkidle")
    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.reload(wait_until="networkidle")
    page.locator("#startButton").evaluate("(button) => button.addEventListener('click', e => e.preventDefault(), {once: true})")
    page.locator("#startButton").click()
    assert page.evaluate("window.testToneCount") == 0


def test_pending_theme_is_kept_on_home_until_synced(page, server, monkeypatch):
    connected = pymysql.connect

    def unavailable(**_kwargs):
        raise pymysql.err.OperationalError(2003, "Database unavailable")

    monkeypatch.setattr(pymysql, "connect", unavailable)
    page.goto(server + "/settings")
    page.get_by_label("Giao diện").select_option("dark")
    page.get_by_role("button", name="Lưu cài đặt").click()
    playwright.expect(page.get_by_role("status")).to_contain_text("trình duyệt")
    monkeypatch.setattr(pymysql, "connect", connected)
    page.goto(server + "/", wait_until="networkidle")
    playwright.expect(page.locator("html")).to_have_attribute("data-theme", "dark")
