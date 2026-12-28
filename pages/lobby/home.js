/**
 * Home Lobby — Hồng Hạnh.
 * Frontend chỉ gọi các API đã được thống nhất; không tự truy vấn database.
 * Dùng PyfiveApi từ static/js/api.js (Core).
 */
(() => {
    "use strict";

    const STORAGE = {
        userId: "pyfive_user_id",
        username: "pyfive_username",
        theme: "pyfive_theme",
    };
    const MAX_NAME_LENGTH = 20;
    const DEFAULT_USER_ID = "1";
    const MODE_LABELS = {
        CLASSIC: "Cổ điển",
        WRAP: "Xuyên tường",
        OBSTACLE: "Có vật cản",
    };

    document.addEventListener("DOMContentLoaded", () => {
        const api = window.PyfiveApi;
        const form = document.getElementById("lobbyForm");
        if (!form) return;

        const nameInput = document.getElementById("playerName");
        const nameCount = document.getElementById("nameCount");
        const nameMessage = document.getElementById("nameMessage");
        const mapGroup = document.getElementById("mapGroup");
        const mapSelect = document.getElementById("mapSelect");
        const mapMessage = document.getElementById("mapMessage");
        const retryMapsButton = document.getElementById("retryMaps");
        const formError = document.getElementById("formError");
        const startButton = document.getElementById("startButton");
        const startButtonText = document.getElementById("startButtonText");
        const scoreCaption = document.getElementById("scoreCaption");
        const scoreStatus = document.getElementById("scoreStatus");
        const topScores = document.getElementById("topScores");

        let cachedMaps = null;
        let mapsRequest = null;
        let scoreRequestNumber = 0;
        let isSubmitting = false;

        if (!api) {
            formError.textContent = "Không tìm thấy PyfiveApi. Vui lòng kiểm tra static/js/api.js trong base.html.";
            startButton.disabled = true;
            return;
        }

        function storageGet(key) {
            try {
                return window.localStorage.getItem(key);
            } catch (_error) {
                return null;
            }
        }

        function storageSet(key, value) {
            try {
                window.localStorage.setItem(key, String(value));
            } catch (_error) {
                // Không chặn việc chơi nếu trình duyệt tắt localStorage.
            }
        }

        function getSelectedValue(name) {
            const selected = form.querySelector(`input[name="${name}"]:checked`);
            return selected ? selected.value : "";
        }

        function updateNameCounter() {
            nameCount.textContent = `${nameInput.value.length}/${MAX_NAME_LENGTH}`;
        }

        function getPlayerName() {
            return nameInput.value.trim().replace(/\s+/g, " ").slice(0, MAX_NAME_LENGTH) || "Player1";
        }

        function renderMaps(maps) {
            mapSelect.replaceChildren(new Option("Chọn bản đồ", ""));
            maps.forEach((map) => {
                if (!map || map.id === undefined || typeof map.name !== "string") return;
                const size = Number(map.grid_size);
                const suffix = Number.isFinite(size) && size > 0 ? ` · ${size}×${size}` : "";
                mapSelect.add(new Option(`${map.name}${suffix}`, String(map.id)));
            });

            const hasMaps = mapSelect.options.length > 1;
            mapSelect.disabled = !hasMaps;
            mapSelect.required = true;
            mapMessage.textContent = hasMaps
                ? "Chọn một bản đồ để bắt đầu ván chơi."
                : "Chưa có bản đồ vật cản trong cơ sở dữ liệu.";
        }

        async function loadMaps(forceReload = false) {
            if (cachedMaps && !forceReload) {
                renderMaps(cachedMaps);
                return;
            }
            if (mapsRequest && !forceReload) return mapsRequest;

            mapMessage.textContent = "Đang tải danh sách bản đồ...";
            mapSelect.disabled = true;
            mapsRequest = (async () => {
                try {
                    const data = await api.get("/api/maps");
                    if (!data || !Array.isArray(data.maps)) {
                        throw new Error("Dữ liệu bản đồ không đúng định dạng.");
                    }
                    cachedMaps = data.maps.length ? data.maps : [{id: "practice", name: "Sân tập", grid_size: 20}];
                    renderMaps(cachedMaps);
                } catch (error) {
                    renderMaps([{id: "practice", name: "Sân tập", grid_size: 20}]);
                    mapSelect.value = "practice";
                    mapMessage.textContent = "Đang dùng sân tập vì không tải được bản đồ.";
                } finally {
                    mapsRequest = null;
                }
            })();
            return mapsRequest;
        }

        function renderScores(records) {
            topScores.replaceChildren();
            if (records.length === 0) {
                const empty = document.createElement("li");
                empty.className = "empty-scores";
                empty.textContent = "Chưa có điểm trong chế độ này.";
                topScores.append(empty);
                return;
            }

            records.slice(0, 5).forEach((record, index) => {
                const item = document.createElement("li");
                item.className = "score-item";

                const rank = document.createElement("span");
                rank.className = "score-rank";
                rank.textContent = `#${index + 1}`;

                const player = document.createElement("span");
                player.className = "score-name";
                player.textContent = String(record.player_name ?? "Người chơi");
                player.title = player.textContent;

                const score = document.createElement("strong");
                score.className = "score-value";
                const numericScore = Number(record.score);
                score.textContent = Number.isFinite(numericScore)
                    ? new Intl.NumberFormat("vi-VN").format(numericScore)
                    : "—";

                item.append(rank, player, score);
                topScores.append(item);
            });
        }

        async function loadTopScores() {
            const mode = getSelectedValue("mode") || "CLASSIC";
            const requestNumber = ++scoreRequestNumber;
            scoreCaption.textContent = `Chế độ ${MODE_LABELS[mode] || mode}`;
            scoreStatus.hidden = false;
            scoreStatus.textContent = "Đang tải bảng điểm...";
            topScores.replaceChildren();

            try {
                const query = new URLSearchParams({ mode, limit: "5" });
                const data = await api.get(`/api/scores?${query.toString()}`);
                if (requestNumber !== scoreRequestNumber) return;
                if (!data || !Array.isArray(data.records)) {
                    throw new Error("Dữ liệu bảng điểm không đúng định dạng.");
                }
                scoreStatus.hidden = true;
                renderScores(data.records);
            } catch (error) {
                if (requestNumber !== scoreRequestNumber) return;
                scoreStatus.hidden = false;
                scoreStatus.textContent = error.message || "Không thể tải bảng điểm.";
            }
        }

        async function applyUserTheme() {
            const userId = storageGet(STORAGE.userId) || DEFAULT_USER_ID;
            try {
                const pending = JSON.parse(storageGet("pyfive_settings_pending_" + userId));
                if (pending && (pending.theme === "light" || pending.theme === "dark")) {
                    document.documentElement.setAttribute("data-theme", pending.theme);
                    return;
                }
            } catch (_error) {
                // Đọc giao diện từ máy chủ nếu không có cấu hình chờ.
            }
            try {
                const query = new URLSearchParams({ user_id: userId });
                const data = await api.get(`/api/settings?${query.toString()}`);
                if (data && (data.theme === "light" || data.theme === "dark")) {
                    document.documentElement.setAttribute("data-theme", data.theme);
                    storageSet(STORAGE.theme, data.theme);
                }
            } catch (_error) {
                // Theme không phải điều kiện bắt buộc để vào game.
            }
        }

        function updateSummary() {
            const labels = Array.from(form.querySelectorAll("input:checked"),
                input => input.labels[0].querySelector("strong").textContent);
            document.querySelector(".section-step").textContent = labels.join(" · ");
        }

        form.addEventListener("change", updateSummary);

        function updateModeUI() {
            const mode = getSelectedValue("mode");
            updateSummary();
            const isObstacleMode = mode === "OBSTACLE";
            mapGroup.hidden = !isObstacleMode;
            mapSelect.required = isObstacleMode;
            if (isObstacleMode) {
                loadMaps();
            } else {
                mapSelect.value = "";
                mapSelect.required = false;
            }
            loadTopScores();
        }

        async function registerPlayer(username) {
            const user = await api.post("/api/users", { username });
            if (!user || user.id === undefined || typeof user.username !== "string") {
                throw new Error("Máy chủ trả về thông tin người chơi không hợp lệ.");
            }
            storageSet(STORAGE.userId, user.id);
            storageSet(STORAGE.username, user.username);
            return user;
        }

        nameInput.addEventListener("input", () => {
            if (nameInput.value.length > MAX_NAME_LENGTH) {
                nameInput.value = nameInput.value.slice(0, MAX_NAME_LENGTH);
            }
            updateNameCounter();
            nameMessage.textContent = "Tên hiển thị trên bảng xếp hạng.";
        });

        form.querySelectorAll('input[name="mode"]').forEach((input) => {
            input.addEventListener("change", updateModeUI);
        });

        retryMapsButton.addEventListener("click", () => loadMaps(true));

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            if (isSubmitting) return;
            formError.textContent = "";

            const playerName = getPlayerName();
            const mode = getSelectedValue("mode") || "CLASSIC";
            const difficulty = getSelectedValue("difficulty") || "EASY";
            const mapId = mode === "OBSTACLE" ? mapSelect.value : "";

            if (!playerName || playerName.length > MAX_NAME_LENGTH) {
                formError.textContent = "Tên người chơi phải có từ 1 đến 20 ký tự.";
                nameInput.focus();
                return;
            }
            if (mode === "OBSTACLE" && !mapId) {
                formError.textContent = "Bạn hãy chọn một bản đồ vật cản trước khi chơi.";
                mapSelect.focus();
                return;
            }

            isSubmitting = true;
            startButton.disabled = true;
            startButtonText.textContent = "ĐANG LƯU NGƯỜI CHƠI...";
            nameInput.value = playerName;

            try {
                const user = await registerPlayer(playerName).catch(error => {
                    if (error.status !== 500) throw error;
                    return {id: "", username: playerName};
                });
                const params = new URLSearchParams({
                    user_id: String(user.id),
                    player_name: user.username,
                    mode,
                    difficulty,
                });
                if (mapId) params.set("map_id", mapId);
                window.location.assign(`/play?${params.toString()}`);
            } catch (error) {
                formError.textContent = error.message || "Không thể lưu người chơi. Vui lòng thử lại.";
                startButton.disabled = false;
                startButtonText.textContent = "BẮT ĐẦU CHƠI";
                isSubmitting = false;
            }
        });

        const rememberedName = storageGet(STORAGE.username);
        if (rememberedName) nameInput.value = rememberedName.slice(0, MAX_NAME_LENGTH);
        updateNameCounter();

        applyUserTheme();

        // Chạy cả lần mở đầu và khi bấm Back: trình duyệt có thể giữ lựa chọn cũ
        // và trạng thái "đang lưu", nên phải đồng bộ lại giao diện.
        window.addEventListener("pageshow", () => {
            isSubmitting = false;
            startButton.disabled = false;
            startButtonText.textContent = "BẮT ĐẦU CHƠI";
            updateNameCounter();
            updateModeUI();
        });
    });
})();
