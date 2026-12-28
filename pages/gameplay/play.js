(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const canvas = document.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const options = Object.fromEntries(new URLSearchParams(location.search));
  const modes = {CLASSIC:"Cổ điển", WRAP:"Xuyên tường", OBSTACLE:"Có vật cản"};
  const levels = {EASY:"Dễ", MEDIUM:"Trung bình", HARD:"Khó"};
  const reasons = {HIT_WALL:"Rắn chạm tường", HIT_SELF:"Rắn tự cắn vào thân", HIT_OBSTACLE:"Rắn đụng vật cản"};
  const vectors = {UP:[0,-1], DOWN:[0,1], LEFT:[-1,0], RIGHT:[1,0]};
  const keys = {w:"UP", a:"LEFT", s:"DOWN", d:"RIGHT", arrowup:"UP", arrowleft:"LEFT", arrowdown:"DOWN", arrowright:"RIGHT"};
  let state, timer, bestKey, best, grid, ready, busy, pendingPause, pendingRestart, failed;
  const turns = [];

  function box(x,y,w,h,r,color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x,y,w,h,r);
    ctx.fill();
  }

  function draw() {
    const n = state.grid_size;
    const scale = canvas.width / n;
    ctx.setTransform(scale,0,0,scale,0,0);
    ctx.fillStyle = "#153c2b";
    ctx.fillRect(0,0,n,n);
    if (grid) {
      ctx.fillStyle = "#19432f";
      for (let y=0; y<n; y++) {
        for (let x=y%2; x<n; x+=2) ctx.fillRect(x,y,1,1);
      }
    }
    for (const [x,y] of state.obstacles) {
      box(x+.04,y+.06,.92,.91,.17,"#708477");
      box(x+.04,y+.04,.92,.74,.17,"#b8c9ba");
    }
    if (state.food) {
      const [x,y] = state.food;
      box(x+.09,y+.2,.82,.76,.36,"#ff635e");
      box(x+.49,y,.32,.17,.09,"#bbef61");
      box(x+.24,y+.32,.16,.13,.07,"#ffd8bc");
    }
    state.snake.forEach(([x,y],i) => {
      box(x+.035,y+.035,.93,.93,i ? .22 : .34,i ? "#82ce43" : "#c4ff5e");
    });
    const [x,y] = state.snake[0];
    const [dx,dy] = vectors[state.direction];
    for (const offset of [-.21,.21]) {
      box(x+.41+dx*.17+dy*offset,y+.41+dy*.17+dx*offset,.18,.18,.09,"#0b291c");
    }
  }

  function overlay(title,message,action) {
    $("overlay").hidden = false;
    $("title").textContent = title;
    $("message").textContent = message;
    $("primary").textContent = action;
    $("primary").hidden = !action;
  }

  function render() {
    draw();
    const over = state.status === "GAME_OVER";
    const paused = state.status === "PAUSED";
    const seconds = state.duration_sec;
    $("time").textContent = [Math.floor(seconds/60),seconds%60].map(v=>String(v).padStart(2,"0")).join(":");
    $("score").textContent = state.score;
    $("length").textContent = state.length;
    if (state.score > best) {
      best = state.score;
      try { localStorage.setItem(bestKey,String(best)); } catch {}
    }
    $("best").textContent = best;
    $("status").textContent = over ? "Kết thúc" : ready ? "Sẵn sàng" : paused ? "Tạm dừng" : "Đang chơi";
    $("pause").disabled = over;
    $("pause").firstChild.textContent = ready ? "Bắt đầu " : paused ? "Tiếp tục " : "Tạm dừng ";
    $("overlay").hidden = true;
    if (over) {
      const saved = state.score_result;
      const note = saved?.error || (saved?.rank ? "Hạng " + saved.rank : "");
      overlay("Kết thúc ván", [reasons[state.death_reason], state.score+" điểm", note].filter(Boolean).join(" · "), "Chơi lại ↻");
    } else if (paused) {
      overlay(ready ? "Sẵn sàng?" : "Tạm dừng",
        ready ? "Vuốt hoặc nhấn phím điều hướng để chơi" : state.score+" điểm · "+$("time").textContent,
        ready ? "Bắt đầu →" : "Tiếp tục →");
    }
  }

  // Chỉ gửi một yêu cầu mỗi lần để phản hồi cũ không ghi đè lượt mới.
  async function run(action) {
    if (busy) {
      if (action === "start") pendingRestart = true;
      return;
    }
    busy = true;
    clearTimeout(timer);
    const start = performance.now();
    try {
      if (action === "start") {
        if (state) PyfiveApi.del("/api/game/"+state.session_id).catch(()=>{});
        state = null;
        pendingPause = false;
        failed = false;
        ready = true;
        turns.length = 0;
        overlay("Đang chuẩn bị…","","");
        state = await PyfiveApi.post("/api/game/start",{...options,paused:true});
        grid = state.show_grid;
        bestKey = JSON.stringify(["pyfive_best",state.player_name,state.mode,state.difficulty,options.map_id]);
        best = 0;
        try { best = Number(localStorage.getItem(bestKey)) || 0; } catch {}
        $("player").textContent = state.player_name + (state.user_id ? "" : " · Khách");
        $("mode").textContent = modes[state.mode];
        $("level").textContent = levels[state.difficulty]+" · "+state.tick_ms+" ms / ô";
      } else {
        const body = {session_id:state.session_id};
        if (action === "pause") {
          body.paused = state.status === "PLAYING";
          if (body.paused) turns.length = 0;
          ready = false;
        } else if (turns.length) body.direction = turns.shift();
        state = await PyfiveApi.post("/api/game/"+action,body);
      }
      render();
    } catch (error) {
      failed = true;
      $("pause").disabled = true;
      overlay("Không thể tiếp tục",error.message,"Thử lại");
    } finally {
      busy = false;
    }
    if (pendingRestart) {
      pendingRestart = false;
      return run("start");
    }
    if (!failed && state.status === "PLAYING") {
      if (pendingPause || document.hidden) {
        pendingPause = false;
        return run("pause");
      }
      const elapsed = action === "tick" ? performance.now()-start : 0;
      timer = setTimeout(()=>run("tick"),Math.max(0,state.tick_ms-elapsed));
    }
  }

  function turn(dir) {
    if (!state || failed || (!ready && state.status !== "PLAYING")) return;
    const prev = turns.at(-1) || state.direction;
    const [x,y] = vectors[prev];
    const [dx,dy] = vectors[dir];
    if (x === -dx && y === -dy) return;
    if (prev !== dir && turns.length < 2) turns.push(dir);
    if (ready) run("pause");
  }

  function toggle() {
    if (!state || failed || state.status === "GAME_OVER") return;
    if (busy) pendingPause = state.status === "PLAYING";
    else run("pause");
  }
  $("primary").onclick = () => failed || state?.status === "GAME_OVER" ? run("start") : toggle();
  $("pause").onclick = toggle;
  $("restart").onclick = () => run("start");
  document.querySelectorAll("[data-dir]").forEach(btn=>btn.onclick=()=>turn(btn.dataset.dir));
  document.addEventListener("keydown",e=>{
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const key = e.key.toLowerCase();
    if (!Object.hasOwn(keys,key) && key !== " " && key !== "r") return;
    e.preventDefault();
    if (e.repeat) return;
    if (key === "r") run("start");
    else if (key === " ") toggle();
    else turn(keys[key]);
  });
  const stage = document.querySelector(".stage");
  let origin;
  stage.onpointerdown = e=>{ origin = [e.clientX,e.clientY]; };
  stage.onpointercancel = ()=>{ origin = null; };
  stage.onpointerup = e=>{
    if (!origin) return;
    const dx=e.clientX-origin[0], dy=e.clientY-origin[1];
    origin=null;
    if (Math.max(Math.abs(dx),Math.abs(dy))<14) return;
    turn(Math.abs(dx)>Math.abs(dy) ? (dx>0?"RIGHT":"LEFT") : (dy>0?"DOWN":"UP"));
  };
  document.addEventListener("visibilitychange",()=>{
    if (document.hidden && state?.status==="PLAYING") toggle();
  });
  window.addEventListener("pagehide",e=>{
    clearTimeout(timer);
    if (!e.persisted && state) fetch("/api/game/"+state.session_id,{method:"DELETE",keepalive:true}).catch(()=>{});
  });
  window.addEventListener("pageshow",e=>{
    if (e.persisted && state?.status === "PLAYING") toggle();
  });
  run("start");
})();
