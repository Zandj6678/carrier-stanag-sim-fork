/* Carrier Recovery dashboard — vanilla JS, no dependencies.
   Visual language: Apple light dashboard + black immersive stage; Liquid Glass
   only on navigation/controls/HUD. Charts follow the validated dataviz palette. */
(() => {
  "use strict";

  const NS = 1852;
  const DECK_ALT = 20;
  const AIM_X = 30;
  const GLIDE_DEG = 3.5;
  const FT_PER_M = 3.28084;
  const KT_PER_MPS = 1.94384;
  const FPM_PER_MPS = 196.85;
  const MAX_HISTORY = 3000;
  const MAX_EVENTS = 200;
  const MAX_PROTOCOL = 200;
  const PARAMS = new URLSearchParams(window.location.search);
  const STATIC_MODE = PARAMS.get("static") === "1";
  const DEBUG = PARAMS.get("debug") === "1";

  const $ = (id) => document.getElementById(id);
  const els = {
    scenario: $("scenario"),
    speed: $("speed"),
    run: $("run"),
    pause: $("pause"),
    statusDot: $("status-dot"),
    statusText: $("status-text"),
    stageTitle: $("stage-title"),
    stageDesc: $("stage-desc"),
    topdown: $("topdown"),
    tooltip: $("stage-tooltip"),
    hudAlt: $("hud-alt"),
    hudGs: $("hud-gs"),
    hudSink: $("hud-sink"),
    hudClr: $("hud-clr"),
    hudClearance: $("hud-clearance"),
    phaseLabel: $("phase-label"),
    simClock: $("sim-clock"),
    outcomePill: $("outcome-pill"),
    statAlt: $("stat-alt"),
    statAltNote: $("stat-alt-note"),
    statSpeed: $("stat-speed"),
    statSpeedNote: $("stat-speed-note"),
    statSink: $("stat-sink"),
    statSinkNote: $("stat-sink-note"),
    statClearanceCard: $("stat-clearance-card"),
    statClrIcon: $("stat-clr-icon"),
    statClr: $("stat-clr"),
    statDeck: $("stat-deck"),
    statMode: $("stat-mode"),
    events: $("events"),
    eventCount: $("event-count"),
    protocol: $("protocol"),
    profile: $("profile"),
    sink: $("sink"),
  };

  const state = {
    scenarios: [],
    run: { scenario: null, time_scale: 20, status: "idle", outcome: null, sim_time: 0 },
    current: null,
    history: [],
    bounds: null,
    phase: null,
    outcome: null,
    speed: 20,
    status: "idle",
    topMap: null,
    profileMap: null,
    sinkMap: null,
    chartTip: null,
  };

  const T = {};
  function readTokens() {
    const cs = getComputedStyle(document.documentElement);
    const get = (name) => cs.getPropertyValue(name).trim();
    T.grid = get("--chart-grid");
    T.axis = get("--chart-axis");
    T.muted = get("--chart-muted");
    T.series = get("--series-1");
    T.series2 = get("--series-2");
    T.good = get("--good");
    T.warning = get("--warning");
    T.critical = get("--critical");
    T.stageSeries = get("--stage-series-1");
    T.stageGrid = get("--stage-grid");
    T.stageMuted = get("--stage-muted");
    T.ink = get("--ink");
    T.ink3 = get("--ink-3");
  }

  // ------------------------------------------------------------------ utils

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const rad = (deg) => (deg * Math.PI) / 180;

  function fmtInt(value) {
    return Number.isFinite(value) ? Math.round(value).toLocaleString("en-US") : "—";
  }
  function fmt1(value) {
    return Number.isFinite(value) ? value.toFixed(1) : "—";
  }
  function clock(t) {
    if (!Number.isFinite(t)) return "T+00:00";
    const s = Math.max(0, Math.floor(t));
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return `T+${mm}:${ss}`;
  }
  function humanEvent(name) {
    return String(name || "").replace(/_/g, " ");
  }

  function clearanceMeta(clearance, deck) {
    if (deck === "BUSY") return { tone: "warning", label: "Deck busy", icon: "!" };
    switch (clearance) {
      case "GRANTED": return { tone: "good", label: "Cleared", icon: "✓" };
      case "DENIED": return { tone: "critical", label: "Denied", icon: "✕" };
      case "REQUESTED": return { tone: "warning", label: "Requested", icon: "…" };
      default: return { tone: "none", label: "None", icon: "–" };
    }
  }

  function eventTone(type) {
    switch (type) {
      case "TOUCHDOWN_ARRESTED":
      case "CLEARANCE_GRANTED":
      case "ROLLOUT_COMPLETE":
      case "CATAPULT_LAUNCH":
        return "good";
      case "WAVEOFF":
      case "BOLTER":
      case "GO_AROUND_INITIATED":
      case "CLEARANCE_DENIED":
      case "CHECK_IN":
        return "warning";
      case "CRASH":
        return "critical";
      case "LSO_CALL":
      case "PATTERN_PHASE":
        return "info";
      default:
        return "neutral";
    }
  }

  function outcomeMeta(outcome) {
    switch (outcome) {
      case "ARRESTED": return { label: "Arrested", tone: "good", title: "Arrested" };
      case "GO_AROUND": return { label: "Go-around", tone: "warning", title: "Go-around" };
      case "BOLTER": return { label: "Bolter", tone: "warning", title: "Bolter" };
      case "WAVEOFF": return { label: "Wave-off", tone: "warning", title: "Wave-off" };
      case "TAKEOFF": return { label: "Airborne", tone: "good", title: "Airborne" };
      case "CRASH": return { label: "Crash", tone: "critical", title: "Crash" };
      case "TIMEOUT": return { label: "Timeout", tone: "warning", title: "Timeout" };
      case "ERROR": return { label: "Error", tone: "critical", title: "Error" };
      default: return null;
    }
  }

  function setText(el, value) {
    if (el) el.textContent = value;
  }

  // ----------------------------------------------------------------- canvas

  function fitCanvas(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.floor(rect.width));
    const h = Math.max(1, Math.floor(rect.height));
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  function extendBounds(pts) {
    if (!state.bounds) {
      state.bounds = { minX: -0.7 * NS, maxX: 0.7 * NS, minY: -0.9 * NS, maxY: 0.9 * NS };
    }
    const b = state.bounds;
    for (const p of pts) {
      b.minX = Math.min(b.minX, p.x);
      b.maxX = Math.max(b.maxX, p.x);
      b.minY = Math.min(b.minY, p.y);
      b.maxY = Math.max(b.maxY, p.y);
    }
    const minSpan = 1.6 * NS;
    if (b.maxX - b.minX < minSpan) {
      const mid = (b.minX + b.maxX) / 2;
      b.minX = mid - minSpan / 2;
      b.maxX = mid + minSpan / 2;
    }
    if (b.maxY - b.minY < minSpan) {
      const mid = (b.minY + b.maxY) / 2;
      b.minY = mid - minSpan / 2;
      b.maxY = mid + minSpan / 2;
    }
  }

  function niceCeil(value) {
    if (!Number.isFinite(value) || value <= 0) return 1;
    const exp = Math.pow(10, Math.floor(Math.log10(value)));
    const f = value / exp;
    const nice = f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10;
    return nice * exp;
  }

  function drawEmpty(ctx, w, h, text) {
    ctx.fillStyle = T.muted;
    ctx.font = "12px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, w / 2, h / 2);
  }

  // ------------------------------------------------------------- top-down

  function drawTopdown() {
    const { ctx, w, h } = fitCanvas(els.topdown);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, w, h);

    extendBounds(state.history);

    const b = state.bounds;
    const pad = 30;
    const spanX = b.maxX - b.minX;
    const spanY = b.maxY - b.minY;
    const scale = Math.min((w - pad * 2) / spanX, (h - pad * 2) / spanY);
    const offX = (w - spanX * scale) / 2;
    const offY = (h - spanY * scale) / 2;
    const tx = (x) => offX + (x - b.minX) * scale;
    const ty = (y) => offY + (b.maxY - y) * scale;
    state.topMap = { scale, tx, ty };

    // range rings around the carrier, every 1 NM
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.09)";
    ctx.fillStyle = T.stageMuted;
    ctx.lineWidth = 1;
    ctx.font = "10px ui-monospace, monospace";
    const maxWorld = Math.max(spanX / 2, spanY / 2);
    const rings = Math.min(5, Math.floor(maxWorld / NS) + 1);
    for (let i = 1; i <= rings; i += 1) {
      const r = i * NS * scale;
      ctx.beginPath();
      ctx.arc(tx(0), ty(0), r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillText(`${i} NM`, tx(0) + r * 0.72, ty(0) - r * 0.72);
    }
    ctx.restore();

    // BRC axis
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.10)";
    ctx.setLineDash([6, 8]);
    ctx.beginPath();
    ctx.moveTo(tx(b.minX), ty(0));
    ctx.lineTo(tx(b.maxX), ty(0));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = T.stageMuted;
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillText("BRC 090", tx(b.minX) + 8, ty(0) - 8);
    ctx.restore();

    // carrier deck: 200 m along +x, 28 m wide
    const deck = { x0: -100, x1: 100, half: 14 };
    ctx.save();
    ctx.fillStyle = "rgba(255,255,255,0.07)";
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.rect(tx(deck.x0), ty(deck.half), (deck.x1 - deck.x0) * scale, deck.half * 2 * scale);
    ctx.fill();
    ctx.stroke();

    // touchdown zone
    ctx.fillStyle = "rgba(57,135,229,0.18)";
    ctx.strokeStyle = "rgba(57,135,229,0.55)";
    ctx.beginPath();
    ctx.rect(tx(0), ty(deck.half), 60 * scale, deck.half * 2 * scale);
    ctx.fill();
    ctx.stroke();

    // arresting wires
    ctx.strokeStyle = "rgba(250,178,25,0.75)";
    ctx.fillStyle = T.stageMuted;
    ctx.font = "9px ui-monospace, monospace";
    [10, 30, 50].forEach((wx, index) => {
      ctx.beginPath();
      ctx.moveTo(tx(wx), ty(deck.half));
      ctx.lineTo(tx(wx), ty(-deck.half));
      ctx.stroke();
      ctx.fillText(String(index + 1), tx(wx) - 2, ty(-deck.half) + 12);
    });

    // centreline
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.moveTo(tx(-140), ty(0));
    ctx.lineTo(tx(140), ty(0));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(255,255,255,0.6)";
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillText("CVN · BRC 090", tx(deck.x0), ty(-deck.half) - 8);
    ctx.restore();

    // trail
    const pts = state.history;
    if (pts.length > 1) {
      ctx.save();
      ctx.strokeStyle = T.stageSeries;
      ctx.globalAlpha = 0.9;
      ctx.lineWidth = 2;
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.beginPath();
      const stride = Math.max(1, Math.floor(pts.length / 1600));
      for (let i = 0; i < pts.length; i += stride) {
        const p = pts[i];
        const px = tx(p.x);
        const py = ty(p.y);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      const last = pts[pts.length - 1];
      ctx.lineTo(tx(last.x), ty(last.y));
      ctx.stroke();
      ctx.restore();
    }

    // aircraft
    const cur = state.current;
    if (cur) {
      const px = tx(cur.x);
      const py = ty(cur.y);
      const heading = Number.isFinite(cur.heading_deg) ? cur.heading_deg : 90;
      const angle = Math.atan2(-Math.cos(rad(heading)), Math.sin(rad(heading)));
      ctx.save();
      ctx.translate(px, py);
      ctx.beginPath();
      ctx.arc(0, 0, 12, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(57,135,229,0.16)";
      ctx.fill();
      ctx.rotate(angle);
      ctx.fillStyle = "#ffffff";
      ctx.strokeStyle = T.stageSeries;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(12, 0);
      ctx.lineTo(-7, 7);
      ctx.lineTo(-3.5, 0);
      ctx.lineTo(-7, -7);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    } else {
      ctx.fillStyle = T.stageMuted;
      ctx.font = "12px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Select a scenario and press Run", w / 2, h / 2 + 40);
      ctx.textAlign = "left";
    }

    drawFlols(ctx, w, h, cur);

    // canvas summary for assistive tech
    if (cur) {
      els.topdown.setAttribute(
        "aria-label",
        `俯视航迹：阶段 ${state.phase || cur.mode}，x ${Math.round(cur.x)} 米，` +
        `y ${Math.round(cur.y)} 米，高度 ${fmtInt(cur.altitude * FT_PER_M)} 英尺，` +
        `航向 ${Math.round(cur.heading_deg)} 度。`
      );
    }

    state.topMap.pick = (localX, localY) => {
      if (!state.history.length) return null;
      let best = null;
      let bestD = 22 * 22;
      for (const p of state.history) {
        const dx = tx(p.x) - localX;
        const dy = ty(p.y) - localY;
        const d = dx * dx + dy * dy;
        if (d < bestD) {
          bestD = d;
          best = p;
        }
      }
      if (!best) return null;
      return `T+${Math.round(best.t)}s · ${Math.round(best.altitude * FT_PER_M)} ft · ` +
             `${Math.round(best.ground_speed * KT_PER_MPS)} kt · ${best.phase || best.mode}`;
    };
  }

  function drawFlols(ctx, w, h, cur) {
    const boxW = 118;
    const boxH = 84;
    const x0 = w - boxW - 16;
    const y0 = 16;
    ctx.save();
    ctx.fillStyle = "rgba(8,8,10,0.55)";
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(x0, y0, boxW, boxH, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "rgba(255,255,255,0.56)";
    ctx.font = "9px ui-monospace, monospace";
    ctx.fillText("FLOLS (SIM)", x0 + 10, y0 + 14);

    const cx = x0 + boxW / 2;
    const cy = y0 + 50;
    // datum lights
    ctx.fillStyle = "rgba(12,163,12,0.9)";
    for (let i = -2; i <= 2; i += 1) {
      ctx.beginPath();
      ctx.arc(cx + i * 14, cy, 2.4, 0, Math.PI * 2);
      ctx.fill();
    }
    // ball: altitude error vs the 3.5 degree path
    let offset = 0;
    if (cur) {
      const desired = cur.x <= AIM_X
        ? DECK_ALT + Math.tan(rad(GLIDE_DEG)) * (AIM_X - cur.x)
        : DECK_ALT;
      offset = clamp((cur.altitude - desired) / 20, -1, 1);
    }
    const ballY = cy - offset * 24;
    ctx.fillStyle = "#fab219";
    ctx.shadowColor = "rgba(250,178,25,0.8)";
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(cx, ballY, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.beginPath();
    ctx.moveTo(cx - 34, cy);
    ctx.lineTo(cx + 34, cy);
    ctx.stroke();
    ctx.restore();
  }

  // ---------------------------------------------------------------- charts

  function chartFrame(canvas) {
    const { ctx, w, h } = fitCanvas(canvas);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, w, h);
    return { ctx, w, h };
  }

  function drawProfile() {
    const { ctx, w, h } = chartFrame(els.profile);
    const pad = { l: 46, r: 18, t: 18, b: 42 };
    const plot = {
      x: pad.l,
      y: pad.t,
      w: Math.max(10, w - pad.l - pad.r),
      h: Math.max(10, h - pad.t - pad.b),
    };
    const right = plot.x + plot.w;
    const bottom = plot.y + plot.h;

    const data = state.history.filter(
      (p) => (p.mode === "APPROACH" || p.mode === "LANDING") && p.distNm >= -0.02 && p.distNm <= 8
    );
    if (data.length < 2) {
      drawEmpty(ctx, w, h, "No approach data yet");
      state.profileMap = null;
      return;
    }

    const maxDist = Math.max(0.6, Math.min(8, Math.max(...data.map((p) => p.distNm))));
    const glideMaxFt = Math.tan(rad(GLIDE_DEG)) * maxDist * NS * FT_PER_M;
    const yMax = niceCeil(Math.max(200, glideMaxFt * 1.15, ...data.map((p) => p.altAglFt)) * 1.08);

    const xOf = (d) => right - (d / maxDist) * plot.w;
    const yOf = (ft) => bottom - (ft / yMax) * plot.h;

    // grid + axes
    ctx.save();
    ctx.strokeStyle = T.grid;
    ctx.lineWidth = 1;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = T.muted;
    for (let i = 0; i <= 4; i += 1) {
      const d = (maxDist * i) / 4;
      const x = xOf(d);
      ctx.beginPath();
      ctx.moveTo(x, plot.y);
      ctx.lineTo(x, bottom);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(d === 0 ? "TD" : `${d.toFixed(2)}`, x, bottom + 18);
    }
    ctx.textAlign = "right";
    for (let i = 0; i <= 4; i += 1) {
      const v = (yMax * i) / 4;
      const y = yOf(v);
      ctx.beginPath();
      ctx.moveTo(plot.x, y);
      ctx.lineTo(right, y);
      ctx.stroke();
      ctx.fillText(`${Math.round(v).toLocaleString("en-US")}`, plot.x - 8, y + 3);
    }
    ctx.textAlign = "left";
    ctx.fillStyle = T.muted;
    ctx.fillText("ft AGL", 4, plot.y + 10);
    ctx.textAlign = "center";
    ctx.fillText("NM to touchdown", plot.x + plot.w / 2, h - 6);
    ctx.textAlign = "left";
    ctx.restore();

    // 3.5 degree reference
    ctx.save();
    ctx.strokeStyle = T.axis;
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(xOf(0), yOf(0));
    ctx.lineTo(xOf(maxDist), yOf(glideMaxFt));
    ctx.stroke();
    ctx.fillStyle = T.muted;
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillText("3.5°", xOf(maxDist * 0.82) + 4, yOf(glideMaxFt * 0.82) - 6);
    ctx.restore();

    // actual path
    ctx.save();
    ctx.strokeStyle = T.series;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.beginPath();
    data.forEach((p, i) => {
      const px = xOf(clamp(p.distNm, 0, maxDist));
      const py = yOf(clamp(p.altAglFt, 0, yMax));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();

    const last = data[data.length - 1];
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = T.series;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(xOf(clamp(last.distNm, 0, maxDist)), yOf(clamp(last.altAglFt, 0, yMax)), 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    state.profileMap = {
      pick(px, py) {
        let best = null;
        let bestD = 18 * 18;
        for (const p of data) {
          const dx = xOf(clamp(p.distNm, 0, maxDist)) - px;
          const dy = yOf(clamp(p.altAglFt, 0, yMax)) - py;
          const d = dx * dx + dy * dy;
          if (d < bestD) {
            bestD = d;
            best = p;
          }
        }
        if (!best) return null;
        return `${best.distNm.toFixed(2)} NM · ${Math.round(best.altAglFt)} ft AGL · ` +
               `sink ${best.sink.toFixed(2)} m/s`;
      },
    };
  }

  function drawSink() {
    const { ctx, w, h } = chartFrame(els.sink);
    const pad = { l: 46, r: 18, t: 18, b: 36 };
    const plot = {
      x: pad.l,
      y: pad.t,
      w: Math.max(10, w - pad.l - pad.r),
      h: Math.max(10, h - pad.t - pad.b),
    };
    const right = plot.x + plot.w;
    const bottom = plot.y + plot.h;

    const all = state.history.filter((p) => Number.isFinite(p.sink));
    if (all.length < 2) {
      drawEmpty(ctx, w, h, "No telemetry yet");
      state.sinkMap = null;
      return;
    }
    const tEnd = all[all.length - 1].t;
    const tStart = Math.max(all[0].t, tEnd - 60);
    const data = all.filter((p) => p.t >= tStart);
    const yMax = Math.max(6, niceCeil(Math.max(...data.map((p) => Math.abs(p.sink))) * 1.2));
    const xOf = (t) => plot.x + ((t - tStart) / Math.max(1, tEnd - tStart)) * plot.w;
    const yOf = (v) => bottom - (clamp(v, 0, yMax) / yMax) * plot.h;

    ctx.save();
    ctx.strokeStyle = T.grid;
    ctx.lineWidth = 1;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = T.muted;
    for (let i = 0; i <= 4; i += 1) {
      const t = tStart + ((tEnd - tStart) * i) / 4;
      const x = xOf(t);
      ctx.beginPath();
      ctx.moveTo(x, plot.y);
      ctx.lineTo(x, bottom);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(`${Math.round(t)}s`, x, bottom + 18);
    }
    ctx.textAlign = "right";
    for (let i = 0; i <= 4; i += 1) {
      const v = (yMax * i) / 4;
      const y = yOf(v);
      ctx.beginPath();
      ctx.moveTo(plot.x, y);
      ctx.lineTo(right, y);
      ctx.stroke();
      ctx.fillText(v.toFixed(1), plot.x - 8, y + 3);
    }
    ctx.textAlign = "left";
    ctx.fillStyle = T.muted;
    ctx.fillText("m/s", 4, plot.y + 10);
    ctx.restore();

    // touchdown limit
    ctx.save();
    ctx.strokeStyle = T.critical;
    ctx.lineWidth = 1.25;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(plot.x, yOf(4.5));
    ctx.lineTo(right, yOf(4.5));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = T.critical;
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillText("4.5 m/s limit", plot.x + 6, yOf(4.5) - 6);
    ctx.restore();

    // series
    ctx.save();
    ctx.strokeStyle = T.series2;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.beginPath();
    data.forEach((p, i) => {
      const px = xOf(p.t);
      const py = yOf(Math.max(0, p.sink));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
    const last = data[data.length - 1];
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = T.series2;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(xOf(last.t), yOf(Math.max(0, last.sink)), 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    state.sinkMap = {
      pick(px, py) {
        let best = null;
        let bestD = 18 * 18;
        for (const p of data) {
          const dx = xOf(p.t) - px;
          const dy = yOf(Math.max(0, p.sink)) - py;
          const d = dx * dx + dy * dy;
          if (d < bestD) {
            bestD = d;
            best = p;
          }
        }
        if (!best) return null;
        return `t=${Math.round(best.t)}s · sink ${best.sink.toFixed(2)} m/s · ` +
               `${Math.round(best.altitude * FT_PER_M)} ft MSL`;
      },
    };
  }

  // --------------------------------------------------------------- tables

  function fillTable(details, rows) {
    if (!details) return;
    const tbody = details.querySelector("tbody");
    if (!tbody) return;
    tbody.textContent = "";
    for (const row of rows) {
      const tr = document.createElement("tr");
      for (const cell of row) {
        const td = document.createElement("td");
        td.textContent = cell;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  function renderTables() {
    const approach = state.history.filter(
      (p) => (p.mode === "APPROACH" || p.mode === "LANDING") && p.distNm >= -0.02
    );
    fillTable(
      $("gs-table"),
      approach.slice(-20).reverse().map((p) => [
        Math.round(p.t),
        p.distNm.toFixed(2),
        Math.round(p.altAglFt),
        p.sink.toFixed(2),
      ])
    );
    fillTable(
      $("sink-table"),
      state.history.slice(-20).reverse().map((p) => [
        Math.round(p.t),
        p.sink.toFixed(2),
        Math.round(p.altitude * FT_PER_M),
      ])
    );
  }

  // --------------------------------------------------------------- render

  function renderStats() {
    const cur = state.current;
    if (!cur) return;
    const altFt = cur.altitude * FT_PER_M;
    const speedKt = cur.airspeed * KT_PER_MPS;
    const sinkFpm = cur.sink_rate * FPM_PER_MPS;

    setText(els.hudAlt, `${fmtInt(altFt)} ft`);
    setText(els.hudGs, `${fmtInt(cur.ground_speed * KT_PER_MPS)} kt`);
    setText(els.hudSink, `${fmtInt(sinkFpm)} fpm`);
    setText(els.hudClr, clearanceMeta(cur.clearance, cur.deck_state).label);

    setText(els.statAlt, fmtInt(altFt));
    setText(els.statAltNote, `AGL ${fmtInt((cur.altitude - DECK_ALT) * FT_PER_M)} ft`);
    setText(els.statSpeed, fmtInt(speedKt));
    setText(els.statSpeedNote, `GS ${fmtInt(cur.ground_speed * KT_PER_MPS)} kt`);
    setText(els.statSink, fmtInt(sinkFpm));
    setText(els.statSinkNote, `${cur.sink_rate.toFixed(2)} m/s`);

    const meta = clearanceMeta(cur.clearance, cur.deck_state);
    const hud = els.hudClearance;
    hud.dataset.state = meta.tone;
    els.statClearanceCard.dataset.state = meta.tone;
    setText(els.statClrIcon, meta.icon);
    setText(els.statClr, meta.label);
    setText(els.statDeck, `Deck ${cur.deck_state === "BUSY" ? "busy" : "clear"}`);
    setText(els.statMode, humanEvent(cur.mode));

    setText(els.phaseLabel, `PHASE ${state.phase || humanEvent(cur.mode)}`);
    setText(els.simClock, clock(cur.sim_time));
  }

  function renderStageTitle() {
    const outcome = state.outcome ? outcomeMeta(state.outcome) : null;
    setText(els.stageTitle, outcome ? outcome.title : "Recovery");
    const pill = els.outcomePill;
    if (outcome) {
      pill.hidden = false;
      pill.textContent = outcome.label.toUpperCase();
      pill.dataset.state = outcome.tone;
    } else {
      pill.hidden = true;
    }
  }

  function renderAll() {
    try {
      renderStats();
      renderStageTitle();
      drawTopdown();
      drawProfile();
      drawSink();
      renderTables();
    } catch (err) {
      state.lastError = String((err && err.stack) || err);
      debugLog("RENDER ERROR: " + state.lastError);
      throw err;
    }
  }

  function debugLog(text) {
    if (!DEBUG) return;
    const el = $("debug");
    if (el) el.textContent += (el.textContent ? "\n" : "") + text;
  }

  // ---------------------------------------------------------- live frames

  function resetRunView() {
    state.history = [];
    state.bounds = null;
    state.phase = null;
    state.outcome = null;
    state.current = null;
    els.events.textContent = "";
    els.protocol.textContent = "";
    setText(els.eventCount, "0");
  }

  function pushSnapshot(s, phase) {
    const item = {
      t: s.sim_time,
      x: s.x,
      y: s.y,
      altitude: s.altitude,
      altAgl: Math.max(0, s.altitude - DECK_ALT),
      altAglFt: Math.max(0, s.altitude - DECK_ALT) * FT_PER_M,
      airspeed: s.airspeed,
      ground_speed: s.ground_speed,
      sink: s.sink_rate,
      sink_rate: s.sink_rate,
      heading: s.heading_deg,
      mode: s.mode,
      phase: phase || state.phase,
      clearance: s.clearance,
      deck: s.deck_state,
      deck_state: s.deck_state,
      sim_time: s.sim_time,
      distNm: (AIM_X - s.x) / NS,
    };
    const last = state.history[state.history.length - 1];
    if (last && item.t < last.t - 1) resetRunView();
    if (!last || item.t !== last.t) {
      state.history.push(item);
      if (state.history.length > MAX_HISTORY) state.history.shift();
    }
    state.current = item;
    if (phase) state.phase = phase;
  }

  function addEvent(event) {
    if (event.event === "PATTERN_PHASE" && event.detail) {
      state.phase = event.detail;
    }
    const item = document.createElement("li");
    item.dataset.tone = eventTone(event.event);
    const time = document.createElement("span");
    time.className = "ev-time";
    time.textContent = clock(event.sim_time);
    const body = document.createElement("span");
    const type = document.createElement("span");
    type.className = "ev-type";
    type.textContent = humanEvent(event.event);
    body.appendChild(type);
    if (event.detail) {
      const detail = document.createElement("span");
      detail.className = "ev-detail";
      detail.textContent = event.detail;
      body.appendChild(detail);
    }
    item.appendChild(time);
    item.appendChild(body);
    els.events.prepend(item);
    while (els.events.children.length > MAX_EVENTS) {
      els.events.removeChild(els.events.lastChild);
    }
    setText(els.eventCount, String(els.events.children.length));
  }

  function addProtocol(frame) {
    const line = document.createElement("div");
    line.className = "stream-line";
    const dir = document.createElement("span");
    dir.className = "dir" + (frame.direction === "vsm->cucs" ? " down" : "");
    dir.textContent = frame.direction === "vsm->cucs" ? "VSM → CUCS" : "CUCS → VSM";
    const payload = document.createElement("span");
    payload.className = "payload";
    const head = `#${frame.sequence} · M${frame.message_id} · `;
    let body = "";
    try {
      body = JSON.stringify(frame.payload);
    } catch (err) {
      body = "{}";
    }
    payload.textContent = head + body;
    line.appendChild(dir);
    line.appendChild(payload);
    const atBottom =
      els.protocol.scrollTop + els.protocol.clientHeight >= els.protocol.scrollHeight - 24;
    els.protocol.appendChild(line);
    while (els.protocol.children.length > MAX_PROTOCOL) {
      els.protocol.removeChild(els.protocol.firstChild);
    }
    if (atBottom) els.protocol.scrollTop = els.protocol.scrollHeight;
  }

  function setStatus(status, outcome) {
    state.run.status = status;
    state.status = status;
    const dot = els.statusDot;
    dot.dataset.state = status === "running" ? "running"
      : status === "paused" ? "paused"
      : status === "done" ? "done"
      : status === "error" ? "error"
      : "idle";
    let text = status;
    if (status === "done" && outcome) text = `done · ${outcome}`;
    setText(els.statusText, text);
    els.pause.textContent = status === "paused" ? "Resume" : "Pause";
    els.pause.setAttribute("aria-pressed", status === "paused" ? "true" : "false");
    els.pause.disabled = !(status === "running" || status === "paused");
  }

  function updateScenarioOptions(list, selected) {
    if (!Array.isArray(list)) return;
    state.scenarios = list;
    if (!els.scenario.options.length || els.scenario.options.length !== list.length) {
      els.scenario.textContent = "";
      for (const scenario of list) {
        const option = document.createElement("option");
        option.value = scenario.name;
        option.textContent = scenario.name;
        els.scenario.appendChild(option);
      }
    }
    if (selected) els.scenario.value = selected;
    const info = list.find((s) => s.name === els.scenario.value);
    if (info && info.description) setText(els.stageDesc, info.description);
  }

  function updateSpeedButtons(scale) {
    const rounded = [1, 5, 20].reduce((best, v) =>
      Math.abs(v - scale) < Math.abs(best - scale) ? v : best, 20);
    state.speed = rounded;
    for (const btn of els.speed.querySelectorAll("button")) {
      const active = Number(btn.dataset.speed) === rounded;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function handleFrame(frame) {
    if (!frame || typeof frame !== "object") return;
    switch (frame.type) {
      case "meta": {
        const run = frame.run || {};
        state.run = { ...state.run, ...run };
        if (Array.isArray(frame.scenarios)) updateScenarioOptions(frame.scenarios, run.scenario);
        updateSpeedButtons(Number(run.time_scale) || state.speed);
        if (run.outcome) state.outcome = run.outcome;
        setStatus(run.status || "idle", run.outcome || null);
        if (run.status === "running" && (!state.current || Number(run.sim_time) < (state.current.t || 0) - 1)) {
          // a new run started
          resetRunView();
        }
        break;
      }
      case "snapshot": {
        const s = frame.state;
        if (!s) break;
        pushSnapshot(s, frame.phase);
        if (state.run.status !== "running") setStatus("running", null);
        renderAll();
        break;
      }
      case "event":
        if (frame.event) addEvent(frame.event);
        if (frame.phase) {
          state.phase = frame.phase;
          setText(els.phaseLabel, `PHASE ${state.phase}`);
        }
        break;
      case "ack":
        break;
      case "protocol":
        addProtocol(frame);
        break;
      case "done": {
        state.outcome = frame.outcome || "TIMEOUT";
        if (frame.state) pushSnapshot(frame.state, state.phase);
        if (Array.isArray(frame.events)) {
          // The event frames were already streamed; only use them if we missed them.
          if (els.events.children.length === 0) frame.events.forEach(addEvent);
        }
        setStatus("done", state.outcome);
        renderAll();
        break;
      }
      case "idle":
        setStatus("idle", null);
        break;
      default:
        break;
    }
  }

  // ---------------------------------------------------------------- hover

  function ensureChartTip() {
    if (state.chartTip) return state.chartTip;
    const tip = document.createElement("div");
    tip.className = "chart-tip";
    tip.hidden = true;
    document.body.appendChild(tip);
    state.chartTip = tip;
    return tip;
  }

  function showTip(clientX, clientY, text) {
    const tip = ensureChartTip();
    tip.textContent = text;
    tip.hidden = false;
    tip.style.left = `${clientX + 14}px`;
    tip.style.top = `${clientY + 14}px`;
  }

  function hideTip() {
    if (state.chartTip) state.chartTip.hidden = true;
  }

  function attachHover(canvas, getMap) {
    canvas.addEventListener("pointermove", (event) => {
      const rect = canvas.getBoundingClientRect();
      const map = getMap();
      if (!map || !map.pick) {
        hideTip();
        return;
      }
      const text = map.pick(event.clientX - rect.left, event.clientY - rect.top);
      if (text) showTip(event.clientX, event.clientY, text);
      else hideTip();
    });
    canvas.addEventListener("pointerleave", hideTip);
  }

  // ------------------------------------------------------------- controls

  async function postJson(path, body) {
    try {
      const response = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return await response.json().catch(() => ({}));
    } catch (err) {
      return { ok: false, error: String(err) };
    }
  }

  async function startRun() {
    const scenario = els.scenario.value;
    if (!scenario) return;
    if (STATIC_MODE) {
      // Static pages have no SSE connection: start the live dashboard with
      // the selected scenario instead of posting into a stream we cannot hear.
      const target = new URL("/", window.location.origin);
      target.searchParams.set("scenario", scenario);
      target.searchParams.set("time_scale", String(state.speed));
      window.location.href = target.toString();
      return;
    }
    resetRunView();
    state.outcome = null;
    renderAll();
    await postJson("/api/run", { scenario, time_scale: state.speed });
  }

  async function togglePause() {
    const action = state.run.status === "paused" ? "resume" : "pause";
    await postJson("/api/control", { action });
  }

  function wireControls() {
    els.run.addEventListener("click", startRun);
    els.pause.addEventListener("click", togglePause);
    els.scenario.addEventListener("change", () => {
      const info = state.scenarios.find((s) => s.name === els.scenario.value);
      if (info && info.description) setText(els.stageDesc, info.description);
    });
    els.speed.addEventListener("click", (event) => {
      const btn = event.target.closest("button[data-speed]");
      if (!btn) return;
      state.speed = Number(btn.dataset.speed);
      updateSpeedButtons(state.speed);
      if (STATIC_MODE) return;
      const scenario = els.scenario.value;
      if (scenario) postJson("/api/run", { scenario, time_scale: state.speed });
    });
    for (const btn of document.querySelectorAll("[data-toggle]")) {
      btn.addEventListener("click", () => {
        const details = document.getElementById(btn.dataset.toggle);
        if (!details) return;
        details.open = !details.open;
        btn.setAttribute("aria-expanded", details.open ? "true" : "false");
        btn.textContent = details.open ? "Hide table" : "Table";
      });
    }
    attachHover(els.topdown, () => state.topMap);
    attachHover(els.profile, () => state.profileMap);
    attachHover(els.sink, () => state.sinkMap);
  }

  // ------------------------------------------------------------------ boot

  async function fetchInitial() {
    try {
      const meta = await (await fetch("/api/meta", { cache: "no-store" })).json();
      handleFrame(meta);
    } catch (err) {
      /* SSE will retry */
    }
    try {
      const latest = await (await fetch("/api/latest", { cache: "no-store" })).json();
      if (latest && latest.type === "snapshot" && !state.current) {
        pushSnapshot(latest.state, latest.phase);
        renderAll();
      }
    } catch (err) {
      /* ignore */
    }
  }

  function connect() {
    if (typeof EventSource === "undefined") {
      setStatus("error", null);
      setText(els.statusText, "SSE unsupported");
      return;
    }
    const source = new EventSource("/events");
    source.onmessage = (event) => {
      try {
        handleFrame(JSON.parse(event.data));
      } catch (err) {
        /* ignore malformed frames */
      }
    };
    source.onopen = () => {
      fetchInitial();
    };
    source.onerror = () => {
      const dot = els.statusDot;
      dot.dataset.state = "paused";
      setText(els.statusText, "reconnecting…");
    };
  }

  async function loadReplay() {
    const scenario = PARAMS.get("scenario") || "case1_pattern";
    const at = PARAMS.get("at");
    const query = new URLSearchParams({ scenario });
    if (at) query.set("upto", at);
    try {
      const response = await fetch(`/api/replay?${query.toString()}`, { cache: "no-store" });
      const data = await response.json();
      if (!data || data.type !== "replay") return;

      resetRunView();
      if (Array.isArray(data.scenarios)) {
        updateScenarioOptions(data.scenarios, scenario);
      }
      if (data.scenario && data.scenario.description) {
        setText(els.stageDesc, data.scenario.description);
      }

      for (const entry of data.reports || []) {
        for (const event of entry.events || []) addEvent(event);
        pushSnapshot(entry.state, state.phase);
      }
      (data.reports || []).forEach((entry, index) => {
        if (index % 8 === 0) {
          addProtocol({
            direction: "vsm->cucs",
            message_id: 300,
            sequence: index + 1,
            payload: entry.state,
          });
        }
      });
      for (const item of data.acks || []) {
        addProtocol({
          direction: "vsm->cucs",
          message_id: 201,
          sequence: item.ack.sequence,
          payload: item.ack,
        });
      }

      state.outcome = data.outcome || null;
      debugLog(
        `replay reports=${(data.reports || []).length} history=${state.history.length} ` +
        `current=${state.current ? Math.round(state.current.t) : "null"} ` +
        `phase=${state.phase} outcome=${state.outcome}`
      );
      updateSpeedButtons(20);
      els.pause.disabled = true;
      if (state.outcome) {
        setStatus("done", state.outcome);
      } else {
        state.status = "idle";
        els.statusDot.dataset.state = "done";
        setText(els.statusText, `replay · ${clock(state.current ? state.current.t : 0)}`);
      }
      renderAll();
    } catch (err) {
      /* the empty stage remains usable */
    }
  }

  function boot() {
    readTokens();
    if (DEBUG) {
      const el = $("debug");
      if (el) el.hidden = false;
      window.addEventListener("error", (event) => {
        debugLog(`JS ERROR: ${event.message} @ ${event.filename}:${event.lineno}`);
      });
      window.addEventListener("unhandledrejection", (event) => {
        debugLog(`JS REJECTION: ${event.reason}`);
      });
    }
    wireControls();
    const resize = () => renderAll();
    window.addEventListener("resize", resize);
    if (typeof ResizeObserver !== "undefined") {
      const observer = new ResizeObserver(resize);
      observer.observe(els.topdown.parentElement);
      observer.observe($("profile").parentElement);
      observer.observe($("sink").parentElement);
    }
    if (STATIC_MODE) {
      (async () => {
        await fetchInitial();
        await loadReplay();
      })();
    } else {
      fetchInitial();
      connect();
      const requested = PARAMS.get("scenario");
      if (requested) {
        const scale = Number(PARAMS.get("time_scale"));
        postJson("/api/run", {
          scenario: requested,
          time_scale: Number.isFinite(scale) && scale > 0 ? scale : state.speed,
        });
      }
    }
    renderAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
