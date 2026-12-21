/**
 * Hàm bọc fetch() dùng chung cho 4 tính năng (Core — Đình Đức).
 *
 * Cách dùng ví dụ:
 *   const data = await PyfiveApi.get("/api/scores?limit=5");
 *   const state = await PyfiveApi.post("/api/game/tick", { session_id });
 */
(function attachPyfiveApi(global) {
  async function request(method, url, body) {
    const options = {
      method: method,
      headers: {
        Accept: "application/json",
      },
    };

    if (body !== undefined && body !== null) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);
    let payload = null;
    try {
      payload = await response.json();
    } catch (_err) {
      payload = null;
    }

    if (!response.ok) {
      const message =
        payload && payload.error
          ? payload.error
          : "Yêu cầu thất bại (HTTP " + response.status + ")";
      const error = new Error(message);
      error.status = response.status;
      error.payload = payload;
      throw error;
    }

    return payload;
  }

  global.PyfiveApi = {
    get: (url) => request("GET", url),
    post: (url, body) => request("POST", url, body),
    put: (url, body) => request("PUT", url, body),
    del: (url) => request("DELETE", url),
  };
})(window);
