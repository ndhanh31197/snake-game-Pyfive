const MODE_VN = {
  CLASSIC: "Cổ điển",
  WRAP: "Xuyên tường",
  OBSTACLE: "Có vật cản",
};
const DIFF_VN = { EASY: "Dễ", MEDIUM: "Trung bình", HARD: "Khó" };
const highlightId = new URLSearchParams(location.search).get("highlight");

let latestRequest = 0;
async function loadScores() {
  const requestId = ++latestRequest;
  const params = new URLSearchParams({
    mode: document.getElementById("filter-mode").value,
    difficulty: document.getElementById("filter-diff").value,
    q: document.getElementById("filter-q").value,
    limit: 20,
  });
  try {
    const data = await PyfiveApi.get("/api/scores?" + params);
    if (requestId === latestRequest) render(data.records);
  } catch {
    if (requestId === latestRequest) showError();
  }
}

function showError() {
  document.getElementById("lb-empty").hidden = true;
  const body = document.getElementById("lb-body");
  body.innerHTML = "";
  const tr = document.createElement("tr");
  const td = document.createElement("td");
  td.colSpan = 6;
  td.textContent = "Không tải được dữ liệu, hãy thử bấm Làm mới.";
  tr.appendChild(td);
  body.appendChild(tr);
}

function render(records) {
  const body = document.getElementById("lb-body");
  document.getElementById("lb-empty").hidden = records.length > 0;
  body.innerHTML = "";
  records.forEach((r, i) => {
    const tr = document.createElement("tr");
    if (String(r.id) === highlightId) tr.classList.add("lb-highlight");
    const cells = [
      "#" + (i + 1),
      r.player_name,
      r.score,
      MODE_VN[r.mode] || r.mode,
      DIFF_VN[r.difficulty] || r.difficulty,
      r.played_at,
    ];
    cells.forEach((value) => {
      const td = document.createElement("td");
      td.textContent = value;
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
}

let timer;
document.getElementById("filter-q").addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(loadScores, 300);
});
["filter-mode", "filter-diff"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadScores),
);
document.getElementById("btn-refresh").addEventListener("click", loadScores);

loadScores();
