/* CVN-73 carrier operations console — multi-entity control + true 3D view.
   No dependencies, no build step, works offline. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const fmt = (n, d = 0) => (Number.isFinite(Number(n)) ? Number(n).toFixed(d) : "—");

  const EVENT_ZH = {
    ARREST: "拦阻着舰", WAVEOFF: "复飞", BOLTER: "逃逸复飞",
    CATAPULT_LAUNCH: "弹射起飞", DECK_FOUL: "甲板冲突",
    MAINT_DISCREPANCY: "维修异常", CAS_BRIEF: "CAS 简报", CRASH: "坠毁",
    CHECK_IN: "报到", BALL_CALL: "球叫", LSO_CALL: "LSO 呼叫", TELEMETRY: "遥测",
    DECK_MOVE: "甲板调度",
  };
  const KEY_TYPES = new Set([
    "ARREST", "WAVEOFF", "BOLTER", "CATAPULT_LAUNCH", "DECK_FOUL",
    "MAINT_DISCREPANCY", "CAS_BRIEF", "CRASH", "DECK_MOVE",
  ]);
  const SEVERITY_ZH = { info: "信息", caution: "注意", warning: "告警", critical: "严重" };
  const TONE_ZH = { good: "正常", warning: "告警", critical: "严重", info: "信息" };
  const PHASE_ZH = {
    LAUNCH: "起飞", AIRBORNE: "任务中", MARSHAL: "待机", APPROACH: "进近",
    GROOVE: "五边", FINAL: "五边末端", "GO_AROUND": "复飞",
    TOUCHDOWN: "着舰", DECK: "甲板", HANGAR: "机库", MAINT: "维修", CAS: "CAS",
  };
  const SOURCE_ZH = {
    CATCC: "空管中心", LSO: "着舰指挥官", DECK: "甲板", MAINT: "机务",
    SIM: "模拟", METOC: "气象", FAC: "前沿空管", JTAC: "联合终端",
    STANAG: "STANAG", API: "接口",
  };
  const REASON_ZH = {
    GLIDESLOPE: "下滑道", LINEUP: "横向对正", "DECK FOUL": "甲板冲突",
    "MISSED WIRES": "未挂索", "HOOK SKIP": "尾钩跳飞", CONTROL: "控制员指令",
    "ELEVATOR MOVING": "升降机运行", FOD: "甲板异物", PERSONNEL: "人员闯入",
    "HYDRAULIC LEAK": "液压泄漏", "RADAR BIT": "雷达自检", ECS: "环控系统",
  };
  const MODE_ZH = { steam: "蒸汽", emals: "电磁" };
  const DECISION_ZH = { GO: "放行", "NO-GO": "禁止" };
  const GRADE_ZH = { OK: "合格", "OK CUT": "合格（切断）" };
  const AC_STATUS_ZH = { MC: "完好", PMC: "部分完好", NMC: "不可用" };
  const MISSION_TYPE_ZH = {
    STRIKE: "打击", CAP: "战斗巡逻", TANKER: "加油", EW: "电子战", SAR: "搜救",
  };
  const MISSION_STATUS_ZH = {
    LAUNCHED: "已起飞", RECOVERING: "回收中", PLANNED: "计划",
    STANDBY: "待命", MAINT: "维修",
  };
  const GEAR_ZH = { DOWN: "放下", UP: "收起" };
  const FLAPS_ZH = { FULL: "全放", HALF: "半放", UP: "收起" };
  const CLEARANCE_ZH = { CLEARED: "已许可", WAVEOFF: "复飞", "—": "—" };
  const DAMAGE_ZH = {
    NONE: "无", "Radar BIT": "雷达自检", ECS: "环控系统",
    "Hydraulic leak": "液压泄漏", "Engine vibration": "发动机振动",
    "ALIS sync": "ALIS 同步",
  };
  const LSO_ZH = { POWER: "加油门", LINEUP: "对正", "ON & ON": "保持", "ROGER BALL": "收到球" };
  const WARNING_ZH = {
    "END SPEED BELOW MINIMUM": "末端速度低于最小值",
    "PEAK G ABOVE LIMIT": "峰值 G 超限",
    "LOW WOD": "甲板风偏低",
  };
  const RULE_ZH = {
    waveoff_detection: "复飞检测", touchdown_dispersion: "着舰散布",
    autograde_lso: "LSO 自动评分", readiness_score: "战备评分",
    danger_close_cas: "CAS 危险距离",
  };
  const FLAG_ZH = {
    CATAPULT_GO: "弹射放行", CATAPULT_NO_GO: "弹射禁止", DANGER_CLOSE: "危险距离",
  };

  function zh(map, value) {
    if (value === null || value === undefined || value === "") return "—";
    return map[value] || value;
  }

  const state = {
    entities: [],
    entityRevs: {},
    selectedId: null,
    filter: "all",
    authority: "observe",
    events: [],
    summary: null,
    pipeline: null,
    missions: [],
    fake: { running: false, rate: 0, demo: null, read_only: true },
    opsMode: "auto",
    lso: {},
    mode: "steam",
    launch: null,
    inputTimer: 0,
    refreshing: false,
    entityTimer: 0,
    statsTimer: 0,
    statsDebounce: 0,
    statsRefreshing: false,
    statsSeq: 0,
    scene: {
      canvas: null, ctx: null, w: 0, h: 0, dpr: 1,
      yaw: 0.0, pitch: 0.08, distance: 1.0,
      dragging: false, moved: 0, lastX: 0, lastY: 0,
      hits: [],
    },
  };

  // ------------------------------------------------------------------ utils
  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
  }

  function toast(text) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = text;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 2200);
  }

  async function getJSON(path) {
    const response = await fetch(path, { cache: "no-store" });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response.json();
  }

  async function postJSON(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.ok === false) {
      throw new Error(data.error || `${path}: HTTP ${response.status}`);
    }
    return data;
  }

  function timeOf(iso) {
    if (!iso) return "--:--:--";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return String(iso).slice(11, 19);
    return date.toISOString().slice(11, 19);
  }

  function toneOf(event) {
    if (!event) return "info";
    if (event.severity === "critical" || event.type === "CRASH") return "critical";
    if (event.type === "ARREST") return "good";
    if (event.type === "CATAPULT_LAUNCH") {
      const decision = event.payload && event.payload.decision;
      return decision === "GO" ? "good" : "warning";
    }
    if (event.type === "CAS_BRIEF") {
      return event.payload && event.payload.danger_close ? "warning" : "info";
    }
    if (event.severity === "warning" || event.severity === "caution") return "warning";
    return "info";
  }

  function isKeyEvent(event) {
    if (!event || !KEY_TYPES.has(event.type)) return false;
    if (event.type === "CAS_BRIEF") {
      return Boolean(event.payload && event.payload.danger_close);
    }
    return true;
  }

  function detailOf(event) {
    const p = event.payload || {};
    switch (event.type) {
      case "ARREST":
        return `第 ${p.wire || "?"} 索 · ${zh(GRADE_ZH, p.grade || "OK")} · ${fmt(p.sink_fpm)} 英尺/分`;
      case "WAVEOFF":
      case "BOLTER":
        return `原因：${zh(REASON_ZH, p.reason)}`;
      case "CATAPULT_LAUNCH":
        return `${zh(MODE_ZH, p.mode)} ${p.drive || ""} · ${fmt(p.end_speed_kt, 1)} 节 · ${zh(DECISION_ZH, p.decision)}`;
      case "DECK_FOUL":
        return zh(REASON_ZH, p.reason) || "甲板受阻";
      case "MAINT_DISCREPANCY":
        return zh(REASON_ZH, p.description) || "维修异常";
      case "DECK_MOVE":
        return p.direction === "down" ? "甲板 → 机库" : "机库 → 甲板";
      case "CAS_BRIEF": {
        const distance = p.friendlies && p.friendlies.distance_m;
        return `友军 ${fmt(distance)} 米 · ${p.danger_close ? "危险距离" : "安全"}`;
      }
      default:
        return (p.rule_flags || []).map((flag) => zh(FLAG_ZH, flag)).join(" / ") || "";
    }
  }

  function phaseGroup(phase) {
    if (["FINAL", "APPROACH", "GROOVE", "GO_AROUND"].includes(phase)) return "approach";
    if (["AIRBORNE", "MARSHAL"].includes(phase)) return "airborne";
    if (phase === "HANGAR") return "hangar";
    if (phase === "MAINT") return "maint";
    return "deck";
  }

  function selectedEntity() {
    return state.entities.find((entity) => entity.aircraft_id === state.selectedId) || null;
  }

  function selectedState() {
    const entity = selectedEntity();
    return (entity && entity.state) || {};
  }

  function decisionFor(entity) {
    if (!entity) return { label: "—", wave: false, approach: false };
    const st = entity.state || {};
    const approach = phaseGroup(entity.phase) === "approach";
    const wave = entity.phase === "GO_AROUND"
      || st.clearance === "WAVEOFF"
      || (approach && (Math.abs(Number(st.glideslope_error_deg) || 0) > 0.45
        || Math.abs(Number(st.lineup_m) || 0) > 4));
    const label = wave ? "复飞" : (approach ? "可着舰" : zh(PHASE_ZH, entity.phase));
    return { label, wave, approach };
  }

  // ---------------------------------------------------------------- entities
  function selectEntity(aircraftId) {
    if (!aircraftId) return;
    state.selectedId = aircraftId;
    renderEntities();
    renderSelected();
    drawScene();
  }

  function chooseDefaultEntity() {
    if (state.selectedId && state.entities.some((e) => e.aircraft_id === state.selectedId)) {
      return;
    }
    const priority = ["FINAL", "APPROACH", "GROOVE", "GO_AROUND", "AIRBORNE", "MARSHAL", "DECK", "HANGAR", "MAINT"];
    const rank = (phase) => {
      const idx = priority.indexOf(phase);
      return idx < 0 ? priority.length : idx;
    };
    const sorted = [...state.entities].sort((a, b) => rank(a.phase) - rank(b.phase));
    state.selectedId = sorted.length ? sorted[0].aircraft_id : null;
  }

  function renderEntities() {
    const list = $("#entityList");
    if (!list) return;
    const filter = state.filter;
    const entities = state.entities.filter((entity) => (
      filter === "all" ? true : phaseGroup(entity.phase) === filter
    ));
    $("#entityCount").textContent = String(state.entities.length);
    list.textContent = "";
    if (!entities.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "该筛选下暂无实体";
      list.appendChild(empty);
      renderOpsPanel();
      return;
    }
    for (const entity of entities) {
      const st = entity.state || {};
      const group = phaseGroup(entity.phase);
      const fuel = clamp(Number(st.fuel_pct) || 0, 0, 100);
      const card = document.createElement("div");
      card.className = "entity-card" + (entity.aircraft_id === state.selectedId ? " selected" : "");
      card.dataset.tone = group;
      card.innerHTML = `
        <span class="dot"></span>
        <div class="who">
          <div class="cs"><b>${esc(entity.callsign || "—")}</b><span>${esc(entity.type || "—")}</span></div>
          <div class="meta">
            <span>${esc(entity.aircraft_id || "—")}</span>
            <span>${fmt(st.speed_kt)} kt</span>
            <span>${fmt(st.alt_ft)} ft</span>
          </div>
        </div>
        <span class="phase">${esc(zh(PHASE_ZH, entity.phase))}</span>
        <span class="fuel"><i style="width:${fuel}%"></i></span>`;
      card.addEventListener("click", () => selectEntity(entity.aircraft_id));
      list.appendChild(card);
    }
    renderOpsPanel();
  }

  async function refreshEntities() {
    if (state.refreshing) return;
    state.refreshing = true;
    const revBefore = { ...(state.entityRevs || {}) };
    try {
      const data = await getJSON("/api/ops/entities");
      const previous = new Map(state.entities.map((e) => [e.aircraft_id, e]));
      state.entities = (data.entities || []).map((fresh) => {
        const id = fresh.aircraft_id;
        const sseSeen = (state.entityRevs || {})[id] || 0;
        const sseBefore = revBefore[id] || 0;
        if (sseSeen > sseBefore && previous.has(id)) {
          const prev = previous.get(id);
          return { ...fresh, phase: prev.phase, state: prev.state, action: prev.action };
        }
        return fresh;
      });
      state.opsMode = data.ops_mode || state.opsMode || "auto";
      // Preserve demo/read_only: the entities endpoint only carries them in
      // some shapes, and dropping them flickers the command buttons every poll.
      state.fake = {
        ...state.fake,
        running: Boolean(data.running),
        ...(data.read_only !== undefined ? { read_only: Boolean(data.read_only) } : {}),
        ...(data.demo !== undefined ? { demo: data.demo } : {}),
      };
      chooseDefaultEntity();
      renderEntities();
      renderSelected();
    } catch (err) {
      $("#apiChip").textContent = "API 离线";
      $("#apiChip").className = "chip crit";
    } finally {
      state.refreshing = false;
    }
  }

  // ------------------------------------------------------------- entity data
  function renderSelected() {
    const entity = selectedEntity();
    const st = selectedState();
    const decision = decisionFor(entity);
    const phase = entity ? zh(PHASE_ZH, entity.phase) : "—";

    $("#sceneTrack").textContent = entity
      ? `跟踪 ${entity.callsign} · ${entity.type}` : "未选择实体";
    $("#dataEntity").textContent = entity
      ? `${entity.callsign} · ${entity.aircraft_id}` : "未选择";
    $("#dataType").textContent = entity ? entity.type || "—" : "—";
    $("#dataMission").textContent = entity
      ? `${entity.mission_id || "—"} ${zh(MISSION_TYPE_ZH, entity.mission_type)}`
      : "—";
    $("#dataPhase").textContent = phase;

    const assign = (id, value) => {
      const el = $(id);
      if (el) el.textContent = value;
    };
    assign("#dSpeed", `${fmt(st.speed_kt)} 节`);
    assign("#dAlt", `${fmt(st.alt_ft)} 英尺`);
    assign("#dVsi", `${fmt(st.vsi_fpm)} 英尺/分`);
    assign("#dAoa", `${fmt(st.aoa_deg, 1)}°`);
    assign("#dG", `${fmt(st.g, 1)} G`);
    assign("#dThrottle", `${fmt(st.throttle_pct)}%`);
    assign("#dFuel", `${fmt(st.fuel_pct)}%`);
    assign("#dHeading", `${fmt(st.heading_deg)}°`);
    assign("#dBank", `${fmt(st.bank_deg, 1)}°`);
    assign("#dPitch", `${fmt(st.pitch_deg, 1)}°`);
    assign("#dGear", zh(GEAR_ZH, st.gear));
    assign("#dFlaps", zh(FLAPS_ZH, st.flaps));
    assign("#dLoadout", st.loadout || "—");
    assign("#dDamage", DAMAGE_ZH[st.damage] || st.damage || "—");
    assign("#dClearance", zh(CLEARANCE_ZH, st.clearance));
    assign("#dWire", st.wire ? `${st.wire} 索` : "—");

    const decisionEl = $("#decisionText");
    decisionEl.textContent = decision.label;
    decisionEl.className = "decision " + (decision.wave ? "wave" : "go");
    $("#trackText").textContent = entity ? entity.callsign : "—";
    $("#lsoText").textContent = state.lso[state.selectedId]
      ? zh(LSO_ZH, state.lso[state.selectedId]) : "—";
    $("#clearanceText").textContent = zh(CLEARANCE_ZH, st.clearance);

    const canOperate = Boolean(state.fake.running && !state.fake.read_only);
    const controllable = state.authority === "control" && entity && canOperate;
    const commandApproach = entity
      && ["FINAL", "APPROACH", "GROOVE"].includes(entity.phase);
    const deck = entity && phaseGroup(entity.phase) === "deck";
    const launching = entity && entity.action === "LAUNCH";
    const canMove = entity && ["HANGAR", "MAINT", "DECK"].includes(entity.phase) && !launching;
    const moveEl = $("#cmdMove");
    if (moveEl) {
      moveEl.textContent = launching ? "弹射排队中" : (entity && entity.phase === "DECK" ? "送入机库" : "升到甲板");
      moveEl.disabled = !(controllable && canMove);
    }
    $("#cmdClear").disabled = !(controllable && commandApproach);
    $("#cmdWaveoff").disabled = !(controllable && commandApproach);
    $("#cmdLaunch").disabled = !(controllable && deck && !launching);
    $("#dataAuthority").textContent = state.authority === "control" ? "操作权" : "只读";
    $("#commandNote").textContent = state.authority === "control"
      ? (entity ? "已接管：可对选中实体下发作业指令" : "已接管：请选择实体")
      : "观察模式：只监视，不下发指令";

    const canvas = state.scene.canvas;
    if (canvas && entity) {
      canvas.setAttribute(
        "aria-label",
        `${entity.type} ${entity.callsign}，${phase}，空速 ${fmt(st.speed_kt)} 节，` +
        `高度 ${fmt(st.alt_ft)} 英尺，迎角 ${fmt(st.aoa_deg, 1)} 度，` +
        `过载 ${fmt(st.g, 1)} G，挂载 ${st.loadout || "—"}，判定 ${decision.label}`,
      );
    }
  }

  function setAuthority(mode) {
    state.authority = mode === "control" ? "control" : "observe";
    for (const button of $$("#authoritySeg button")) {
      button.classList.toggle("active", button.dataset.auth === state.authority);
    }
    const box = $(".authority");
    if (box) box.classList.toggle("control", state.authority === "control");
    const chip = $("#authorityChip");
    chip.textContent = state.authority === "control" ? "操作权" : "观察员";
    chip.className = "chip " + (state.authority === "control" ? "good" : "muted");
    renderSelected();
    renderOpsPanel();
  }

  function renderOpsPanel() {
    const mode = state.opsMode === "manual" ? "manual" : "auto";
    for (const button of $$("#opsModeSeg button")) {
      button.classList.toggle("active", button.dataset.opsmode === mode);
    }
    const label = $("#opsModeLabel");
    if (label) label.textContent = mode === "auto" ? "托管 · 自动排序" : "手动 · 操作员排序";
    const deckChip = $("#deckChip");
    if (deckChip) deckChip.textContent = `甲板作业中 · ${mode === "auto" ? "托管" : "手动"}`;

    const hangar = state.entities.filter((e) => ["HANGAR", "MAINT"].includes(e.phase));
    const deck = state.entities.filter((e) => e.phase === "DECK");
    const air = state.entities.filter(
      (e) => ["FINAL", "APPROACH", "GROOVE", "GO_AROUND"].includes(e.phase),
    );
    const setCount = (id, n) => { const el = $(id); if (el) el.textContent = String(n); };
    setCount("#hangarCount", hangar.length);
    setCount("#deckCount", deck.length);
    setCount("#airCount", air.length);
    const can = state.authority === "control" && state.fake.running && !state.fake.read_only;
    for (const button of $$("#opsModeSeg button")) {
      button.disabled = !can;
    }
    const row = (entity, buttons) => {
      const st = entity.state || {};
      const btns = buttons.map(([cmd, text, cls, disabled]) => (
        `<button class="btn ${cls || ""}" data-cmd="${cmd}" data-id="${esc(entity.aircraft_id)}" ${can && !disabled ? "" : "disabled"}>${text}</button>`
      )).join("");
      return `<div class="queue-row">
        <span class="who"><b>${esc(entity.callsign || "—")}</b><span>${esc(zh(PHASE_ZH, entity.phase))} ${fmt(st.fuel_pct)}%</span></span>
        ${btns}</div>`;
    };
    const renderQueue = (id, items, builder, emptyText) => {
      const el = $(id);
      if (!el) return;
      el.innerHTML = items.length ? items.map(builder).join("") : `<div class="empty">${emptyText}</div>`;
    };
    renderQueue("#queueHangar", hangar,
      (e) => row(e, [["to_deck", e.phase === "MAINT" ? "修复升甲板" : "升甲板"]]),
      "机库为空");
    renderQueue("#queueDeck", deck,
      (e) => (e.action === "LAUNCH"
        ? row(e, [["launch", "弹射排队中", "primary", true]])
        : row(e, [["launch", "弹射", "primary"], ["to_hangar", "送机库"]])),
      "甲板无待命机");
    renderQueue("#queueAir", air,
      (e) => (["FINAL", "APPROACH", "GROOVE"].includes(e.phase)
        ? row(e, [["clear", "许可"], ["waveoff", "复飞", "danger"]])
        : row(e, [])),
      "无进近飞机");
    for (const button of $$(".queue-row [data-cmd]")) {
      button.addEventListener("click", () => {
        sendCommand(button.dataset.cmd, button.dataset.id);
      });
    }
  }

  async function sendCommand(action, aircraftId) {
    if (state.authority !== "control") { toast("请先接管控制权"); return; }
    const modeAction = action === "auto" || action === "manual";
    let targetId = aircraftId || "";
    if (!modeAction) {
      const entity = aircraftId
        ? state.entities.find((e) => e.aircraft_id === aircraftId)
        : selectedEntity();
      if (!entity) { toast("请先选择实体"); return; }
      targetId = entity.aircraft_id;
    }
    const labels = {
      waveoff: "已下令复飞", clear: "已确认许可", launch: "已排入弹射",
      to_deck: "已升到甲板", to_hangar: "已送入机库",
      auto: "已切到托管", manual: "已切到手动",
    };
    try {
      const data = await postJSON("/api/ops/command", {
        aircraft_id: targetId,
        action,
        reason: "CONTROL",
      });
      if (data.ops_mode) state.opsMode = data.ops_mode;
      const name = targetId
        ? (state.entities.find((e) => e.aircraft_id === targetId) || {}).callsign
        : "";
      toast(`${name ? name + " · " : ""}${labels[action] || action}`);
      await refreshEntities();
      setTimeout(refreshEntities, 500);
    } catch (err) {
      toast("指令失败：" + err.message);
    }
  }

  // -------------------------------------------------------------- event feed
  function renderEvents() {
    const list = $("#eventList");
    if (!list) return;
    list.textContent = "";
    if (!state.events.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "暂无关键事件";
      list.appendChild(empty);
    }
    for (const event of state.events) {
      const tone = toneOf(event);
      const row = document.createElement("div");
      row.className = "event-row";
      row.dataset.tone = tone;
      row.innerHTML = `
        <span class="t">${esc(timeOf(event.event_time))}</span>
        <span class="type">${esc(zh(EVENT_ZH, event.type))}</span>
        <span class="detail">${esc(event.aircraft_id || "—")} · ${esc(detailOf(event))}</span>
        <span class="sev sev-${esc(tone)}">${esc(zh(SEVERITY_ZH, event.severity || "info"))}</span>`;
      row.addEventListener("click", () => {
        if (event.aircraft_id) selectEntity(event.aircraft_id);
      });
      list.appendChild(row);
    }
    $("#eventCount").textContent = String(state.events.length);
  }

  function setAlert(text, tone) {
    const strip = $("#alertStrip");
    if (!strip) return;
    strip.textContent = text;
    strip.className = "alert-strip" + (tone ? " " + tone : "");
  }

  function addEvent(event) {
    if (!event) return;
    if (event.type === "LSO_CALL" && event.aircraft_id) {
      state.lso[event.aircraft_id] = (event.payload || {}).call || "";
    }
    const entity = state.entities.find((item) => item.aircraft_id === event.aircraft_id);
    if (entity && event.payload && event.payload.state) {
      entity.state = { ...event.payload.state };
      entity.phase = event.payload.state.phase
        || (event.type === "WAVEOFF" || event.type === "BOLTER" ? "GO_AROUND" : event.phase)
        || entity.phase;
      state.entityRevs[event.aircraft_id] = (state.entityRevs[event.aircraft_id] || 0) + 1;
      if (event.type === "WAVEOFF" || event.type === "BOLTER") entity.action = "BALL";
      else if (event.type === "ARREST") entity.action = "CLEAR_DECK";
      else if (event.type === "DECK_MOVE") {
        entity.action = (event.payload && event.payload.direction === "down") ? "HANGAR" : "DECK_READY";
      } else if (event.type === "CATAPULT_LAUNCH") entity.action = "CHECK_IN";
      if (event.aircraft_id === state.selectedId) renderSelected();
      renderEntities();
    }
    if (!isKeyEvent(event)) return;
    state.events.unshift(event);
    if (state.events.length > 40) state.events.pop();
    renderEvents();
    const tone = toneOf(event);
    setAlert(
      `${timeOf(event.event_time)}Z · ${event.aircraft_id || "—"} · ` +
      `${zh(EVENT_ZH, event.type)} · ${detailOf(event)}`,
      tone === "critical" ? "crit" : (tone === "warning" ? "warn" : ""),
    );
    if (event.aircraft_id === state.selectedId) renderSelected();
  }

  // ------------------------------------------------------------------- stats
  function scheduleStatsRefresh() {
    // Debounce handle only: the 2.5 s polling interval lives on
    // state.statsTimer and must not be clobbered here.
    if (state.statsDebounce) return;
    state.statsDebounce = setTimeout(() => {
      state.statsDebounce = 0;
      refreshStats();
    }, 800);
  }

  async function refreshStats() {
    if (state.statsRefreshing) return;
    state.statsRefreshing = true;
    const token = ++state.statsSeq;
    try {
      const [summary, pipeline, missions] = await Promise.all([
        getJSON("/api/ops/summary"),
        getJSON("/api/ops/pipeline"),
        getJSON("/api/ops/missions"),
      ]);
      if (token !== state.statsSeq) return;
      state.summary = summary;
      state.pipeline = pipeline;
      state.missions = missions.missions || [];
      renderStats();
    } catch (_err) {
      /* API chip already reflects connectivity */
    } finally {
      state.statsRefreshing = false;
    }
  }

  function renderStats() {
    const summary = state.summary;
    if (!summary) return;
    const recovery = summary.recovery || {};
    $("#boardingRate").textContent = recovery.passes
      ? `${fmt(recovery.boarding_rate, 1)}%` : "—";
    $("#passCounts").textContent = recovery.passes
      ? `${recovery.passes} 次进近 · 拦阻${recovery.arrest} 复飞${recovery.waveoff} 逃逸${recovery.bolter}`
      : "暂无进近记录";

    const aircraft = state.entities;
    const mc = aircraft.filter((item) => item.status === "MC").length;
    const down = aircraft.filter((item) => item.status && item.status !== "MC");
    $("#mcCount").textContent = aircraft.length ? `${mc}/${aircraft.length}` : "—";
    $("#nmcList").textContent = down.length
      ? down.map((item) => `${item.callsign} ${zh(AC_STATUS_ZH, item.status)}`).join(" · ")
      : "全部可用";

    const active = state.missions.filter(
      (mission) => mission.status === "LAUNCHED" || mission.status === "RECOVERING",
    );
    const listed = active.length ? active : state.missions.slice(0, 2);
    $("#missionCount").textContent = String(active.length);
    $("#missionList").textContent = listed.length
      ? listed.map((mission) => `${mission.mission_id} ${zh(MISSION_TYPE_ZH, mission.type)} ${zh(MISSION_STATUS_ZH, mission.status)}`).join(" · ")
      : "—";

    const db = summary.db || {};
    $("#dbPath").textContent = db.path ? db.path.split(/[\\/]/).slice(-2).join("\\") : "—";
    $("#dbRows").textContent = String(db.events ?? 0);
    $("#dbCats").textContent = String(db.catapult_runs ?? 0);
    const counts = summary.counts || {};
    const severity = counts.by_severity || {};
    $("#pipelineCounts").textContent =
      `${counts.total || 0} 事件 · ` +
      Object.entries(severity).map(([key, value]) => `${zh(SEVERITY_ZH, key)}:${value}`).join(" / ");

    const pipeline = state.pipeline;
    if (pipeline) {
      $("#ruleStrip").innerHTML = (pipeline.rules || [])
        .map((rule) => `<span><b>${esc(zh(RULE_ZH, rule.name))}</b> v${esc(rule.version)} ${rule.enabled ? "启用" : "停用"}</span>`)
        .join("<span>·</span>");
    }

    const fake = state.fake || {};
    $("#fakeState").textContent = fake.running
      ? `运行中 · ${fmt(fake.rate, 1)} 条/秒 · 固定脚本` : "已停止";
    $("#fakeToggle").textContent = fake.running ? "停止演示" : "启动演示";
    const demoSelect = $("#demoSelect");
    if (demoSelect) {
      demoSelect.disabled = Boolean(fake.running);
      if (fake.demo) demoSelect.value = fake.demo;
    }
    $("#sourceChip").textContent = fake.running ? "数据源 演示脚本" : "数据源 API";
    $("#sourceChip").className = "chip " + (fake.running ? "warn" : "muted");
  }

  // ---------------------------------------------------------------- catapult
  function modeValue() {
    return state.mode === "steam"
      ? { pressure_psi: Number($("#drive").value) }
      : { energy_mj: Number($("#drive").value) };
  }

  function formatDrive() {
    const value = Number($("#drive").value);
    if (state.mode === "steam") {
      $("#driveLabel").textContent = "压力";
      $("#driveVal").textContent = `${value.toLocaleString()} PSI`;
    } else {
      $("#driveLabel").textContent = "能量";
      $("#driveVal").textContent = `${value} MJ`;
    }
  }

  function setMode(mode) {
    state.mode = mode;
    for (const button of $$("#modeSeg button")) {
      button.classList.toggle("active", button.dataset.mode === mode);
    }
    const drive = $("#drive");
    if (mode === "steam") {
      drive.min = "3000"; drive.max = "5000"; drive.step = "100"; drive.value = "3800";
    } else {
      drive.min = "50"; drive.max = "120"; drive.step = "1"; drive.value = "80";
    }
    formatDrive();
    scheduleSimulate();
  }

  function scheduleSimulate() {
    clearTimeout(state.inputTimer);
    state.inputTimer = setTimeout(simulateLaunch, 140);
  }

  async function simulateLaunch() {
    try {
      const data = await postJSON("/api/ops/catapult/simulate", {
        mode: state.mode,
        weight_lb: Number($("#weight").value),
        wod_kt: Number($("#wod").value),
        stroke_m: 95,
        ...modeValue(),
      });
      state.launch = data.result;
      renderLaunch(data.result);
    } catch (err) {
      toast("弹射仿真失败：" + err.message);
    }
  }

  function renderLaunch(result) {
    if (!result) return;
    $("#endSpeed").textContent = `${fmt(result.end_speed_kt, 1)} 节`;
    $("#peakG").textContent = `${fmt(result.peak_g, 2)} G`;
    $("#launchText").textContent = zh(DECISION_ZH, result.decision);
    $("#launchText").style.color = result.decision === "GO" ? "var(--green)" : "var(--red)";
    $("#launchWarnings").textContent = result.warnings.length
      ? result.warnings.map((warning) => zh(WARNING_ZH, warning)).join("；")
      : "模型正常";
  }

  async function commitLaunch() {
    const entity = selectedEntity();
    if (!entity) { toast("请先选择实体"); return; }
    try {
      const data = await postJSON("/api/ops/ingest", {
        type: "CATAPULT_LAUNCH",
        source: "SIM",
        severity: "info",
        mission_id: entity.mission_id || "M-2041",
        aircraft_id: entity.aircraft_id,
        pilot_id: entity.pilot_id || "P-019",
        phase: "LAUNCH",
        payload: {
          mode: state.mode,
          weight_lb: Number($("#weight").value),
          wod_kt: Number($("#wod").value),
          stroke_m: 95,
          ...modeValue(),
        },
      });
      toast(`${entity.callsign} · ${zh(EVENT_ZH, data.event.type)} ${zh(DECISION_ZH, data.event.payload.decision)}`);
      await refreshStats();
    } catch (err) {
      toast("接入失败：" + err.message);
    }
  }

  // ------------------------------------------------------------------ 3D math
  const LIGHT = { x: 0.35, y: 0.86, z: 0.36 };
  function vec(x, y, z) { return { x, y, z }; }
  function vsub(a, b) { return vec(a.x - b.x, a.y - b.y, a.z - b.z); }
  function vcross(a, b) {
    return vec(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
  }
  function vdot(a, b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
  function vnorm(a) {
    const len = Math.hypot(a.x, a.y, a.z) || 1;
    return vec(a.x / len, a.y / len, a.z / len);
  }
  function vlerp(a, b, t) { return vec(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t); }

  function cameraBasis(pos, target) {
    const forward = vnorm(vsub(target, pos));
    const right = vnorm(vcross(forward, vec(0, 1, 0)));
    const up = vcross(right, forward);
    return { pos, forward, right, up };
  }

  function projectPoint(point, basis, w, h, fov, warp = 0) {
    const d = vsub(point, basis.pos);
    const cx = vdot(d, basis.right);
    const cy = vdot(d, basis.up);
    const cz = vdot(d, basis.forward);
    if (cz < 1.2) return null;
    const focal = (h / 2) / Math.tan(fov / 2);
    let x = w / 2 + (cx * focal) / cz;
    let y = h / 2 - (cy * focal) / cz;
    if (warp) {
      const nx = (x - w / 2) / (w / 2);
      const ny = (y - h / 2) / (h / 2);
      const k = 1 + warp * (nx * nx + ny * ny);
      x = w / 2 + nx * (w / 2) * k;
      y = h / 2 + ny * (h / 2) * k;
    }
    return { x, y, z: cz };
  }

  function rotateY(point, angle, center) {
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const dx = point.x - center.x;
    const dz = point.z - center.z;
    return vec(center.x + dx * cos + dz * sin, point.y, center.z - dx * sin + dz * cos);
  }

  function entityWorldPosition(entity, asContact = false) {
    const st = (entity && entity.state) || {};
    const id = String((entity && entity.aircraft_id) || "");
    const digits = id.replace(/\D/g, "");
    const n = digits ? parseInt(digits.slice(-5), 10) : 0;
    const phase = entity ? entity.phase : "DECK";
    const group = phaseGroup(phase);
    if (phase === "MARSHAL") {
      return vec(-120 + (n % 4) * 70, 95 + (n % 3) * 25, -300 - (n % 3) * 60);
    }
    if (group === "airborne") {
      return vec(-240 + (n % 5) * 100, 180 + (n % 4) * 35, -420 - (n % 3) * 85);
    }
    if (group === "approach") {
      if (asContact) {
        if (phase === "GO_AROUND") {
          return vec((n % 2 ? 1 : -1) * 45, 24 + (n % 3) * 5, -22 - (n % 3) * 12);
        }
        if (phase === "APPROACH") {
          return vec(-90 + (n % 4) * 50, 34 + (n % 3) * 14, -72 - (n % 4) * 24);
        }
        return vec(-70 + (n % 3) * 45, 24 + (n % 2) * 12, -42 - (n % 3) * 18);
      }
      const lineup = clamp(Number(st.lineup_m) || 0, -10, 10);
      const alt = clamp(Number(st.alt_ft) || 0, 0, 8000);
      if (phase === "GO_AROUND") {
        return vec(lineup * 1.4 + (n % 2 ? 28 : -28), 20 + (n % 3) * 4, 18 + (n % 3) * 6);
      }
      if (phase === "APPROACH") {
        return vec(
          lineup * 1.4 + ((n % 3) - 1) * 8,
          11 + alt * 0.008,
          34 - (n % 4) * 10,
        );
      }
      return vec(lineup * 1.4, 8.5 + alt * 0.008, 2 - (n % 3) * 10);
    }
    if (phase === "MAINT") return vec(24, 6.8, -150);
    return vec(-22 + (n % 5) * 9, 6.8, -90 - (n % 4) * 26);
  }

  function sceneCamera(entity) {
    const st = (entity && entity.state) || {};
    const aircraft = entity ? entityWorldPosition(entity) : vec(0, 8.5, 2);
    const heading = Number(st.heading_deg) || 90;
    const yaw = ((heading - 90) * Math.PI) / 180;
    const camYaw = yaw + state.scene.yaw;
    const dist = 37 * state.scene.distance;
    const height = 7.0 + state.scene.pitch * 26;
    const pos = vec(
      aircraft.x + Math.sin(camYaw) * dist,
      aircraft.y + height,
      aircraft.z + Math.cos(camYaw) * dist,
    );
    const fx = -Math.sin(yaw);
    const fz = -Math.cos(yaw);
    const target = vec(aircraft.x + fx * 56, aircraft.y + 2.0, aircraft.z + fz * 56);
    return { aircraft, camera: pos, target };
  }

  function entityMarkerPosition(entity, index) {
    const group = phaseGroup(entity.phase);
    if (group === "approach") {
      return vec(
        -90 + (index % 5) * 45,
        13 + (index % 3) * 6,
        -120 - (index % 5) * 34,
      );
    }
    if (group === "airborne") {
      return vec(
        -240 + (index % 5) * 100,
        105 + (index % 4) * 22,
        -500 - (index % 3) * 60,
      );
    }
    if (group === "maint") return vec(24, 3, -225);
    return vec(-12 + (index % 6) * 4.5, 2.4, -205 + (index % 4) * 14);
  }

  // ------------------------------------------------ vector aircraft models
  function jetSegments(type, loadout) {
    const t = String(type || "").toUpperCase();
    const isF35 = t.includes("F-35") || t.includes("F35");
    const isEA = t.includes("EA-18") || t.includes("EA18");
    const segs = [];
    const S = (a, b, kind = "air") => segs.push({
      a: vec(a[0], a[1], a[2]), b: vec(b[0], b[1], b[2]), kind,
    });
    const mirror = (a, b, kind = "air") => {
      S(a, b, kind);
      S([-a[0], a[1], a[2]], [-b[0], b[1], b[2]], kind);
    };
    const ring = (cx, cy, cz, rx, ry, kind = "engine") => {
      const points = [];
      for (let i = 0; i < 10; i += 1) {
        const ang = (i / 10) * Math.PI * 2;
        points.push([cx + Math.cos(ang) * rx, cy + Math.sin(ang) * ry, cz]);
      }
      for (let i = 0; i < points.length; i += 1) {
        S(points[i], points[(i + 1) % points.length], kind);
      }
    };
    const missile = (x, y, z, len, kind = "store") => {
      S([x, y, z], [x, y, z + len], kind);
      S([x - 0.18, y, z], [x + 0.18, y, z], kind);
      S([x - 0.18, y, z + len], [x, y, z + len + 0.45], kind);
      S([x + 0.18, y, z + len], [x, y, z + len + 0.45], kind);
      S([x - 0.25, y, z + len - 0.4], [x + 0.25, y, z + len - 0.4], kind);
    };
    const bomb = (x, y, z, kind = "store") => {
      S([x - 0.22, y, z - 0.5], [x + 0.22, y, z - 0.5], kind);
      S([x - 0.22, y, z - 0.5], [x - 0.28, y, z + 1.1], kind);
      S([x + 0.22, y, z - 0.5], [x + 0.28, y, z + 1.1], kind);
      S([x - 0.28, y, z + 1.1], [x + 0.28, y, z + 1.1], kind);
    };
    const pod = (x, y, z0, z1, r, kind = "store") => {
      ring(x, y, z0, r, r, kind);
      ring(x, y, z1, r, r, kind);
      S([x - r, y, z0], [x - r, y, z1], kind);
      S([x + r, y, z0], [x + r, y, z1], kind);
      S([x, y - r, z0], [x, y - r, z1], kind);
      S([x, y + r, z0], [x, y + r, z1], kind);
    };

    if (isF35) {
      // F-35C: single engine, faceted stealth fuselage, larger wing.
      S([0, -0.15, -8.6], [0, 0.2, -8.0], "air");
      S([0, 0.2, -8.0], [0, 0.55, -5.0], "air");
      S([0, 0.55, -5.0], [0, 0.85, -2.2], "air");
      S([0, 0.85, -2.2], [0, 0.65, 4.2], "air");
      S([0, 0.65, 4.2], [0, 0.3, 7.4], "air");
      S([0, 0.3, 7.4], [0, 0.1, 8.2], "engine");
      for (const side of [-1, 1]) {
        S([0, 0.2, -8.0], [side * 0.9, 0.05, -5.6], "panel");
        S([side * 0.9, 0.05, -5.6], [side * 1.5, 0.0, -1.8], "air");
        S([side * 1.5, 0.0, -1.8], [side * 1.15, 0.0, 4.6], "air");
        S([side * 1.15, 0.0, 4.6], [side * 0.75, 0.15, 7.6], "air");
        S([side * 1.5, 0.0, -1.8], [side * 6.5, 0.0, 3.3], "air");
        S([side * 6.5, 0.0, 3.3], [side * 6.5, 0.0, 4.2], "air");
        S([side * 6.5, 0.0, 4.2], [side * 1.6, 0.0, 4.9], "air");
        S([side * 1.6, 0.0, 4.9], [side * 1.5, 0.0, -1.8], "air");
        S([side * 0.8, 0.4, 5.0], [side * 1.7, 0.45, 5.3], "panel");
        S([side * 1.7, 0.45, 5.3], [side * 2.15, 2.1, 7.4], "air");
        S([side * 2.15, 2.1, 7.4], [side * 1.5, 2.1, 7.5], "air");
        S([side * 1.5, 2.1, 7.5], [side * 0.85, 0.45, 6.2], "air");
        S([side * 0.9, 0.2, 6.2], [side * 3.1, 0.2, 8.0], "air");
        S([side * 3.1, 0.2, 8.0], [side * 3.2, 0.2, 8.5], "air");
        S([side * 3.2, 0.2, 8.5], [side * 0.9, 0.2, 7.0], "air");
        S([side * 0.34, 0.9, -4.4], [side * 0.34, 1.05, -2.4], "canopy");
        S([side * 0.34, 1.05, -2.4], [0, 0.9, -1.6], "canopy");
        S([0, 0.55, -5.4], [side * 0.34, 0.9, -4.4], "canopy");
        S([side * 0.8, -0.35, -1.0], [side * 0.8, -0.35, 4.0], "panel");
      }
      ring(0, 0, 8.3, 0.62, 0.5, "engine");
      S([-0.8, -0.35, -1], [0.8, -0.35, -1], "panel");
      S([-0.8, -0.35, 4], [0.8, -0.35, 4], "panel");
      if (loadout && !["—", "-"].includes(loadout)) {
        bomb(0, -0.55, 0.5);
      }
    } else {
      // F/A-18E/F and EA-18G: twin tails, twin engines, LEX.
      S([0, -0.12, -9.7], [0, 0.3, -8.2], "air");
      S([0, 0.3, -8.2], [0, 0.7, -5.4], "air");
      S([0, 0.7, -5.4], [0, 0.95, -3.0], "air");
      S([0, 0.95, -3.0], [0, 0.82, 5.2], "air");
      S([0, 0.82, 5.2], [0, 0.55, 8.2], "air");
      for (const side of [-1, 1]) {
        S([0, 0.3, -8.2], [side * 0.62, 0.1, -7.0], "panel");
        S([side * 0.62, 0.1, -7.0], [side * 0.98, 0.02, -3.2], "air");
        S([side * 0.98, 0.02, -3.2], [side * 0.92, 0.12, 4.8], "air");
        S([side * 0.92, 0.12, 4.8], [side * 0.66, 0.25, 8.0], "air");
        S([side * 0.98, 0.02, -3.2], [side * 0.9, -0.42, 4.0], "air");
        S([side * 0.9, -0.42, 4.0], [side * 0.66, -0.3, 7.9], "air");
        S([side * 0.5, 0.3, -5.6], [side * 2.0, 0.12, -1.4], "air");
        S([side * 2.0, 0.12, -1.4], [side * 3.05, 0.06, 0.2], "air");
        S([side * 2.0, 0.08, -0.8], [side * 6.9, 0.08, 3.2], "air");
        S([side * 6.9, 0.08, 3.2], [side * 6.9, 0.08, 4.2], "air");
        S([side * 6.9, 0.08, 4.2], [side * 2.2, 0.05, 4.6], "air");
        S([side * 2.2, 0.05, 4.6], [side * 2.0, 0.08, -0.8], "air");
        S([side * 1.4, 0.45, 5.8], [side * 2.0, 0.45, 6.0], "air");
        S([side * 2.0, 0.45, 6.0], [side * 2.65, 2.8, 8.2], "air");
        S([side * 2.65, 2.8, 8.2], [side * 3.1, 2.8, 8.3], "air");
        S([side * 3.1, 2.8, 8.3], [side * 2.45, 0.45, 6.3], "air");
        S([side * 2.45, 0.45, 6.3], [side * 1.4, 0.45, 5.8], "air");
        S([side * 1.1, 0.2, 6.8], [side * 3.8, 0.22, 9.0], "air");
        S([side * 3.8, 0.22, 9.0], [side * 3.9, 0.22, 9.6], "air");
        S([side * 3.9, 0.22, 9.6], [side * 1.2, 0.2, 8.0], "air");
        S([side * 0.38, 0.9, -4.4], [side * 0.36, 1.0, -2.4], "canopy");
        S([side * 0.36, 1.0, -2.4], [0, 0.95, -2.1], "canopy");
        S([0, 0.7, -5.4], [side * 0.38, 0.9, -4.4], "canopy");
        S([side * 1.1, -0.2, -0.8], [side * 1.1, 0.35, 2.4], "panel");
        S([side * 1.1, -0.2, 2.4], [side * 1.1, 0.35, 2.4], "panel");
      }
      ring(0.8, 0, 8.4, 0.5, 0.45, "engine");
      ring(-0.8, 0, 8.4, 0.5, 0.45, "engine");
      if (loadout && !["—", "-"].includes(loadout)) {
        if (String(loadout).includes("A2A")) {
          missile(2.8, -0.15, 0.2, 1.6);
          missile(-2.8, -0.15, 0.2, 1.6);
          missile(4.2, -0.15, 0.6, 1.6);
          missile(-4.2, -0.15, 0.6, 1.6);
        }
        if (String(loadout).includes("A2G")) {
          bomb(2.7, -0.45, 0.8);
          bomb(-2.7, -0.45, 0.8);
        }
        pod(0, -0.62, 0.2, 4.2, 0.38, "store");
      }
      if (isEA || String(loadout).toUpperCase().includes("EW")) {
        pod(7.0, 0.05, 2.4, 4.6, 0.32, "store");
        pod(-7.0, 0.05, 2.4, 4.6, 0.32, "store");
        pod(2.35, -0.5, 0.8, 3.2, 0.3, "store");
        pod(-2.35, -0.5, 0.8, 3.2, 0.3, "store");
      }
    }
    return segs;
  }

  function transformSegments(segs, origin, rollDeg, pitchDeg, yawDeg, scale = 1) {
    const rr = (rollDeg * Math.PI) / 180;
    const rp = (pitchDeg * Math.PI) / 180;
    const ry = (yawDeg * Math.PI) / 180;
    const cr = Math.cos(rr); const sr = Math.sin(rr);
    const cp = Math.cos(rp); const sp = Math.sin(rp);
    const cy = Math.cos(ry); const sy = Math.sin(ry);
    const out = [];
    for (const seg of segs) {
      const convert = (p) => {
        let x = p.x * scale * cr - p.y * scale * sr;
        let y = p.x * scale * sr + p.y * scale * cr;
        let z = p.z * scale;
        const y2 = y * cp - z * sp;
        const z2 = y * sp + z * cp;
        y = y2; z = z2;
        const x2 = x * cy + z * sy;
        const z3 = -x * sy + z * cy;
        return vec(origin.x + x2, origin.y + y, origin.z + z3);
      };
      out.push({ a: convert(seg.a), b: convert(seg.b), kind: seg.kind });
    }
    return out;
  }

  const SENSOR_STYLE = {
    air: { color: "rgba(125,255,176,.95)", width: 1.25, glow: 9, alpha: 1 },
    panel: { color: "rgba(80,215,145,.42)", width: 1, glow: 0, alpha: .8 },
    canopy: { color: "rgba(120,235,255,.85)", width: 1, glow: 5, alpha: .95 },
    store: { color: "rgba(255,209,102,.9)", width: 1, glow: 4, alpha: .95 },
    engine: { color: "rgba(255,175,80,.9)", width: 1.2, glow: 6, alpha: .95 },
    grid: { color: "rgba(80,190,255,.26)", width: 1, glow: 0, alpha: 1 },
    deck: { color: "rgba(110,230,255,.58)", width: 1.1, glow: 0, alpha: 1 },
    bright: { color: "rgba(150,255,215,.95)", width: 1.3, glow: 5, alpha: 1 },
  };

  function line3D(ctx, a, b, basis, w, h, fov, style, warp = 0.08) {
    const pa = projectPoint(a, basis, w, h, fov, warp);
    const pb = projectPoint(b, basis, w, h, fov, warp);
    if (!pa || !pb) return;
    ctx.save();
    ctx.globalAlpha = style.alpha ?? 1;
    ctx.strokeStyle = style.color;
    ctx.lineWidth = style.width || 1;
    if (style.glow) {
      ctx.shadowColor = style.color;
      ctx.shadowBlur = style.glow;
    }
    ctx.beginPath();
    ctx.moveTo(pa.x, pa.y);
    ctx.lineTo(pb.x, pb.y);
    ctx.stroke();
    ctx.restore();
  }

  function fill3D(ctx, points, basis, w, h, fov, color) {
    const projected = points.map((p) => projectPoint(p, basis, w, h, fov, 0.08));
    if (projected.some((q) => !q)) return;
    ctx.save();
    ctx.fillStyle = color;
    ctx.beginPath();
    projected.forEach((q, index) => {
      if (index === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
    });
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawCarrierSolid(ctx, basis, w, h, fov) {
    const deckY = 6;
    const centerZ = -190;
    const deck = [
      vec(-30, deckY, -60), vec(30, deckY, -60), vec(24, deckY, -300),
      vec(0, deckY, -332), vec(-24, deckY, -300),
    ];
    const hull = deck.map((p) => vec(p.x * 0.84, 0.4, p.z));
    const faces = [];
    const addFace = (points, color) => faces.push({ points, color });

    // solid sea (no grid)
    fill3D(ctx, [
      vec(-2200, 0, -12), vec(2200, 0, -12),
      vec(2200, 0, -2400), vec(-2200, 0, -2400),
    ], basis, w, h, fov, "rgba(2,9,12,.96)");

    // deck top + landing area
    addFace(deck, [62, 80, 88]);
    const center = vec(0, deckY + 0.05, centerZ);
    const angle = 0.15;
    const corner = (x, z) => rotateY(vec(x, deckY + 0.06, z), angle, center);
    addFace([corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)],
      [38, 54, 60]);
    addFace([corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162)],
      [44, 60, 66]);

    // hull sides
    for (let i = 0; i < deck.length; i += 1) {
      const j = (i + 1) % deck.length;
      addFace([deck[i], deck[j], hull[j], hull[i]], [38, 52, 58]);
    }

    // angled deck sides / thickness
    for (let i = 0; i < 4; i += 1) {
      const a = [corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)][i];
      const b = [corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)][(i + 1) % 4];
      addFace([a, b, vec(b.x, 5.2, b.z), vec(a.x, 5.2, a.z)], [18, 28, 33]);
    }

    // island / bridge / mast
    const box = (x0, x1, y0, y1, z0, z1, color) => {
      const p = [
        vec(x0, y0, z0), vec(x1, y0, z0), vec(x1, y0, z1), vec(x0, y0, z1),
        vec(x0, y1, z0), vec(x1, y1, z0), vec(x1, y1, z1), vec(x0, y1, z1),
      ];
      addFace([p[4], p[5], p[6], p[7]], color);
      addFace([p[0], p[1], p[5], p[4]], [color[0] * .8, color[1] * .8, color[2] * .8]);
      addFace([p[1], p[2], p[6], p[5]], [color[0] * .65, color[1] * .65, color[2] * .65]);
      addFace([p[2], p[3], p[7], p[6]], [color[0] * .75, color[1] * .75, color[2] * .75]);
      addFace([p[3], p[0], p[4], p[7]], [color[0] * .7, color[1] * .7, color[2] * .7]);
    };
    box(20, 32, deckY, 25, -204, -158, [82, 98, 104]);
    box(21, 31, 25, 31, -196, -165, [98, 114, 120]);
    box(25.5, 26.5, 31, 40, -182.5, -181.5, [135, 150, 155]);
    box(23, 29, 29, 30.2, -190, -182, [115, 130, 135]);

    // elevators
    addFace([
      vec(18, deckY + 0.07, -92), vec(30, deckY + 0.07, -92),
      vec(30, deckY + 0.07, -116), vec(18, deckY + 0.07, -116),
    ], [38, 52, 58]);
    addFace([
      vec(-30, deckY + 0.07, -240), vec(-18, deckY + 0.07, -240),
      vec(-18, deckY + 0.07, -264), vec(-30, deckY + 0.07, -264),
    ], [38, 52, 58]);

    // project, shade, sort, draw
    const projected = [];
    for (const face of faces) {
      const pts = [];
      let ok = true;
      for (const p of face.points) {
        const q = projectPoint(p, basis, w, h, fov, 0.08);
        if (!q) { ok = false; break; }
        pts.push(q);
      }
      if (!ok) continue;
      let depth = 0;
      for (const q of pts) depth += q.z;
      depth /= pts.length;
      const a = face.points[0];
      const b = face.points[1];
      const c = face.points[2];
      const normal = vnorm(vcross(vsub(b, a), vsub(c, a)));
      const lum = 0.52 + 0.48 * Math.abs(vdot(normal, vnorm(LIGHT)));
      const fog = clamp((depth - 160) / 650, 0, 0.55);
      const r = face.color[0] * lum * (1 - fog) + 3 * fog;
      const g = face.color[1] * lum * (1 - fog) + 9 * fog;
      const bl = face.color[2] * lum * (1 - fog) + 13 * fog;
      projected.push({
        pts, depth,
        fill: `rgb(${Math.round(clamp(r, 0, 255))},${Math.round(clamp(g, 0, 255))},${Math.round(clamp(bl, 0, 255))})`,
      });
    }
    projected.sort((a, b) => b.depth - a.depth);
    for (const face of projected) {
      ctx.save();
      ctx.fillStyle = face.fill;
      ctx.strokeStyle = "rgba(120,220,255,.08)";
      ctx.beginPath();
      face.pts.forEach((q, index) => {
        if (index === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawDeckWire(ctx, basis, w, h, fov) {
    const deckY = 6;
    const centerZ = -190;
    const style = SENSOR_STYLE.deck;
    const faint = { ...style, color: "rgba(94,215,255,.28)" };
    const bright = SENSOR_STYLE.bright;

    // flight deck outline (stern near camera, bow away)
    const deck = [
      vec(-30, deckY, -60), vec(30, deckY, -60), vec(24, deckY, -300),
      vec(0, deckY, -332), vec(-24, deckY, -300),
    ];
    for (let i = 0; i < deck.length; i += 1) {
      line3D(ctx, deck[i], deck[(i + 1) % deck.length], basis, w, h, fov, style);
    }

    // hull sides down to the waterline
    const hull = deck.map((p) => vec(p.x * 0.84, 0.4, p.z));
    for (let i = 0; i < hull.length; i += 1) {
      line3D(ctx, hull[i], hull[(i + 1) % hull.length], basis, w, h, fov, faint);
      line3D(ctx, deck[i], hull[i], basis, w, h, fov, faint);
    }

    // angled landing area
    const center = vec(0, deckY + 0.05, centerZ);
    const angle = 0.15;
    const corner = (x, z) => rotateY(vec(x, deckY + 0.05, z), angle, center);
    const landing = [
      corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302),
    ];
    for (let i = 0; i < landing.length; i += 1) {
      line3D(ctx, landing[i], landing[(i + 1) % landing.length], basis, w, h, fov, bright);
    }
    // landing area centreline dashes
    for (let z = -86; z >= -292; z -= 16) {
      line3D(ctx, corner(-0.5, z), corner(-0.5, z - 8), basis, w, h, fov, bright);
      line3D(ctx, corner(0.5, z), corner(0.5, z - 8), basis, w, h, fov, bright);
    }
    // touchdown box + 3 wires
    const touch = [
      corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162),
    ];
    for (let i = 0; i < 4; i += 1) {
      line3D(ctx, touch[i], touch[(i + 1) % 4], basis, w, h, fov,
        { ...bright, color: "rgba(255,209,102,.9)" });
    }
    for (let i = 0; i < 3; i += 1) {
      const z = -128 - i * 10;
      line3D(ctx, corner(-11, z), corner(11, z), basis, w, h, fov,
        { ...bright, color: "rgba(210,255,235,.95)", width: 1.5 });
    }

    // catapult tracks
    for (const offset of [-4, 4]) {
      const a = corner(offset - 7, -304);
      const b = corner(offset + 5, -176);
      line3D(ctx, a, b, basis, w, h, fov,
        { ...faint, color: "rgba(255,209,102,.34)" });
      for (let t = 0; t < 1; t += 0.14) {
        const p = vlerp(a, b, t);
        line3D(ctx, p, vlerp(a, b, t + 0.05), basis, w, h, fov,
          { ...bright, color: "rgba(255,209,102,.55)" });
      }
    }

    // deck edge lights
    for (let z = -70; z >= -300; z -= 22) {
      for (const side of [-1, 1]) {
        const x = side * 29 * (1 - Math.max(0, (-z - 260) / 70) * 0.2);
        const p = vec(x, deckY + 0.08, z);
        line3D(ctx, p, vec(p.x, p.y, p.z - 1), basis, w, h, fov,
          { color: "rgba(140,255,210,.8)", width: 1.4, glow: 5, alpha: 1 });
      }
    }

    // island + mast on starboard
    const islandBase = [
      vec(20, deckY, -158), vec(32, deckY, -158), vec(32, 25, -158),
      vec(20, 25, -158), vec(20, deckY, -204), vec(32, deckY, -204),
      vec(32, 25, -204), vec(20, 25, -204),
    ];
    const islandEdges = [
      [0, 1], [1, 2], [2, 3], [3, 0],
      [4, 5], [5, 6], [6, 7], [7, 4],
      [0, 4], [1, 5], [2, 6], [3, 7],
    ];
    for (const [a, b] of islandEdges) {
      line3D(ctx, islandBase[a], islandBase[b], basis, w, h, fov, style);
    }
    // mast
    const mastTop = vec(26, 40, -182);
    line3D(ctx, vec(26, 25, -182), mastTop, basis, w, h, fov, bright);
    line3D(ctx, mastTop, vec(20, 31, -182), basis, w, h, fov, faint);
    line3D(ctx, mastTop, vec(32, 31, -182), basis, w, h, fov, faint);
    line3D(ctx, vec(26, 34, -182), vec(26, 35, -170), basis, w, h, fov, faint);

    // elevators
    for (const [x0, z0, x1, z1] of [[18, -92, 30, -92], [-30, -240, -18, -240]]) {
      const e = [
        vec(x0, deckY + 0.06, z0), vec(x1, deckY + 0.06, z0),
        vec(x1, deckY + 0.06, z1), vec(x0, deckY + 0.06, z1),
      ];
      for (let i = 0; i < 4; i += 1) {
        line3D(ctx, e[i], e[(i + 1) % 4], basis, w, h, fov, faint);
      }
    }

    // FLOLS at the port side of the landing area
    const flols = corner(-24, -92);
    for (let i = 0; i < 5; i += 1) {
      const a = vec(flols.x - 0.8, flols.y + 0.6 + i * 0.7, flols.z);
      const b = vec(flols.x + 0.8, flols.y + 0.6 + i * 0.7, flols.z);
      line3D(ctx, a, b, basis, w, h, fov,
        { color: i === 3 ? "rgba(140,255,180,.95)" : "rgba(255,190,80,.85)",
          width: 1.5, glow: 5, alpha: 1 });
    }
    line3D(ctx, flols, vec(flols.x, flols.y + 6, flols.z), basis, w, h, fov, faint);

    // wake / sea interaction behind the stern
    for (let i = 0; i < 5; i += 1) {
      const z = -54 + i * 7;
      line3D(ctx, vec(-25 - i * 2, 0.1, z), vec(-39 - i * 3, 0.1, z - 8), basis, w, h, fov,
        { ...faint, color: "rgba(94,215,255,.18)" });
      line3D(ctx, vec(25 + i * 2, 0.1, z), vec(39 + i * 3, 0.1, z - 8), basis, w, h, fov,
        { ...faint, color: "rgba(94,215,255,.18)" });
    }

    // projected deck label
    const label = projectPoint(vec(0, deckY + 2, -120), basis, w, h, fov, 0.08);
    if (label) {
      ctx.save();
      ctx.fillStyle = "rgba(94,215,255,.45)";
      ctx.font = "10px Courier New, monospace";
      ctx.fillText("CVN-73 · BRC 090", label.x - 46, label.y + 30);
      ctx.restore();
    }
    const islandTag = projectPoint(vec(26, 34, -182), basis, w, h, fov, 0.08);
    if (islandTag) {
      ctx.save();
      ctx.fillStyle = "rgba(0,8,6,.7)";
      ctx.fillRect(islandTag.x - 24, islandTag.y - 22, 64, 26);
      ctx.fillStyle = "rgba(150,255,215,.9)";
      ctx.font = "700 12px Courier New, monospace";
      ctx.fillText("CVN-73", islandTag.x - 20, islandTag.y - 8);
      ctx.fillStyle = "rgba(94,215,255,.5)";
      ctx.font = "8px Courier New, monospace";
      ctx.fillText("CARRIER", islandTag.x - 20, islandTag.y + 2);
      ctx.restore();
    }
  }

  function placeContactLabel(ctx, w, h, x, y, width, height) {
    const rects = state.scene.labelRects || (state.scene.labelRects = []);
    const candidates = [y - 12, y + 2, y - 26, y + 16, y - 40, y + 30, y - 54];
    let chosen = y;
    for (const candidate of candidates) {
      const cy = clamp(candidate, 34, h - 150);
      const rect = { x, y: cy - 9, w: width, h: height };
      const overlap = rects.some((item) => (
        rect.x < item.x + item.w && rect.x + rect.w > item.x
        && rect.y < item.y + item.h && rect.y + rect.h > item.y
      ));
      if (!overlap) {
        rects.push(rect);
        chosen = cy;
        break;
      }
    }
    return chosen;
  }

  function contactWorldPosition(entity, index) {
    const group = phaseGroup(entity.phase);
    if (group === "approach") {
      return vec(
        -85 + (index % 4) * 48,
        28 + (index % 3) * 18,
        -92 - (index % 4) * 46,
      );
    }
    if (group === "airborne") {
      return vec(
        -260 + (index % 5) * 115,
        185 + (index % 4) * 36,
        -520 - (index % 3) * 85,
      );
    }
    if (group === "maint") {
      return vec(22, 6.8, -150);
    }
    return vec(-20 + (index % 5) * 10, 6.8, -88 - (index % 5) * 30);
  }

  function drawContactModel(ctx, other, index, basis, w, h, fov, selectedId) {
    if (other.aircraft_id === selectedId) return;
    const group = phaseGroup(other.phase);
    if (group === "hangar") return;
    const pos = entityWorldPosition(other, true);
    const st = other.state || {};
    const scale = group === "airborne" ? 0.68 : (group === "approach" ? 0.62 : 0.82);
    const yaw = (Number(st.heading_deg) || 90) - 90;
    const model = transformSegments(
      jetSegments(other.type, st.loadout),
      pos,
      Number(st.bank_deg) || 0,
      Number(st.pitch_deg) || 0,
      yaw,
      scale,
    );
    const color = group === "approach" ? "rgba(255,209,102,.72)"
      : group === "maint" ? "rgba(255,93,93,.55)"
        : group === "deck" ? "rgba(109,255,166,.38)"
          : "rgba(94,215,255,.62)";
    for (const seg of model) {
      line3D(ctx, seg.a, seg.b, basis, w, h, fov,
        { color, width: 1, glow: 0, alpha: .85 }, 0.08);
    }
    const center = projectPoint(vec(pos.x, pos.y, pos.z), basis, w, h, fov, 0.08);
    if (!center) return;
    const parts = String(other.callsign || "?").trim().split(/\s+/);
    const short = `${(parts[0] || "?")[0]}${parts[1] || ""}`;
    const label = `${short} · ${String(other.aircraft_id || "").slice(-3)}`;
    ctx.font = "9px Courier New, monospace";
    const labelW = ctx.measureText(label).width + 8;
    const labelX = clamp(center.x + 7, 4, w - labelW - 4);
    const labelY = placeContactLabel(ctx, w, h, labelX, center.y - 4, labelW, 12);
    ctx.save();
    ctx.fillStyle = "rgba(0,8,5,.72)";
    ctx.fillRect(labelX - 3, labelY - 9, labelW, 12);
    ctx.fillStyle = color;
    ctx.fillText(label, labelX, labelY);
    ctx.restore();
    state.scene.hits.push({
      x: center.x, y: center.y,
      r: Math.max(18, labelW / 2 + 8),
      id: other.aircraft_id,
      box: { x0: labelX - 4, y0: labelY - 10, x1: labelX + labelW, y1: labelY + 4 },
    });
  }

  function drawScene() {
    const canvas = state.scene.canvas;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.floor(rect.width));
    const h = Math.max(1, Math.floor(rect.height));
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    state.scene.w = w;
    state.scene.h = h;
    state.scene.ctx = ctx;

    const entity = selectedEntity();
    const st = selectedState();
    const decision = decisionFor(entity);
    const { aircraft, camera, target } = sceneCamera(entity);
    const basis = cameraBasis(camera, target);
    const fov = (72 * Math.PI) / 180;
    const alert = decision.wave;

    // pure phosphor black
    ctx.fillStyle = "#000503";
    ctx.fillRect(0, 0, w, h);

    state.scene.hits = [];
    state.scene.labelRects = [];
    // far airborne traffic is drawn before the solid carrier so the hull occludes it
    if (entity) {
      state.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) === "airborne") {
          drawContactModel(ctx, other, index, basis, w, h, fov, entity.aircraft_id);
        }
      });
    }

    drawCarrierSolid(ctx, basis, w, h, fov);
    drawDeckWire(ctx, basis, w, h, fov);

    if (entity && phaseGroup(entity.phase) === "approach") {
      const touchdown = vec(0, 6.2, -142);
      const start = vec(aircraft.x, aircraft.y, aircraft.z);
      for (let i = 0; i < 12; i += 1) {
        const t0 = i / 12;
        const t1 = t0 + 0.045;
        line3D(ctx, vlerp(start, touchdown, t0), vlerp(start, touchdown, t1),
          basis, w, h, fov,
          { color: "rgba(109,255,166,.34)", width: 1, glow: 0, alpha: 1 });
      }
    }

    // horizon line
    line3D(ctx, vec(-1800, 0, -880), vec(1800, 0, -880), basis, w, h, fov,
      { color: "rgba(94,215,255,.24)", width: 1, glow: 0, alpha: 1 });

    if (entity) {
      state.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) !== "airborne") {
          drawContactModel(ctx, other, index, basis, w, h, fov, entity.aircraft_id);
        }
      });
    }

    if (entity && entity.phase !== "HANGAR") {
      const yaw = (Number(st.heading_deg) || 90) - 90;
      const model = transformSegments(
        jetSegments(entity.type, st.loadout),
        aircraft,
        Number(st.bank_deg) || 0,
        Number(st.pitch_deg) || 0,
        yaw,
      );

      const center = projectPoint(aircraft, basis, w, h, fov, 0.08);
      const trailKey = `${entity.aircraft_id}:${state.scene.session || 0}`;
      if (state.scene.trailId !== trailKey) {
        state.scene.trailId = trailKey;
        state.scene.trail = [];
      }
      const trail = state.scene.trail || (state.scene.trail = []);
      if (center) {
        trail.push({ x: center.x, y: center.y });
        if (trail.length > 55) trail.shift();
      }
      ctx.save();
      for (let i = 1; i < trail.length; i += 1) {
        const a = trail[i - 1];
        const b = trail[i];
        const alpha = (i / trail.length) * 0.26;
        ctx.strokeStyle = alert
          ? `rgba(255,93,93,${alpha})` : `rgba(109,255,166,${alpha})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
      ctx.restore();

      // projected model bounds for the lock box
      let minX = Infinity; let minY = Infinity; let maxX = -Infinity; let maxY = -Infinity;
      for (const seg of model) {
        let style = SENSOR_STYLE[seg.kind] || SENSOR_STYLE.air;
        if (alert && (seg.kind === "air" || seg.kind === "canopy")) {
          style = { ...style, color: "rgba(255,93,93,.95)" };
        }
        line3D(ctx, seg.a, seg.b, basis, w, h, fov, style, 0.08);
        const pa = projectPoint(seg.a, basis, w, h, fov, 0.08);
        const pb = projectPoint(seg.b, basis, w, h, fov, 0.08);
        for (const q of [pa, pb]) {
          if (!q) continue;
          minX = Math.min(minX, q.x); maxX = Math.max(maxX, q.x);
          minY = Math.min(minY, q.y); maxY = Math.max(maxY, q.y);
        }
      }

      // selected aircraft lock frame
      if (Number.isFinite(minX)) {
        const color = alert ? "rgba(255,93,93,.9)" : "rgba(125,255,176,.9)";
        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.1;
        ctx.shadowColor = color;
        ctx.shadowBlur = 5;
        const pad = 10;
        const x0 = minX - pad; const y0 = minY - pad;
        const x1 = maxX + pad; const y1 = maxY + pad;
        ctx.beginPath();
        ctx.moveTo(x0, y0 + 14); ctx.lineTo(x0, y0); ctx.lineTo(x0 + 14, y0);
        ctx.moveTo(x1 - 14, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y0 + 14);
        ctx.moveTo(x0, y1 - 14); ctx.lineTo(x0, y1); ctx.lineTo(x0 + 14, y1);
        ctx.moveTo(x1 - 14, y1); ctx.lineTo(x1, y1); ctx.lineTo(x1, y1 - 14);
        ctx.stroke();
        ctx.shadowBlur = 0;
        ctx.fillStyle = color;
        ctx.font = "9px Courier New, monospace";
        ctx.fillText(`TRACK · ${entity.type || ""} ${entity.callsign || ""}`, x0, y0 - 6);
        ctx.fillText("LOCK", x1 - 24, y0 - 6);
        ctx.restore();
      }

      // afterburner vectors (rotated with the model, single-engine for F-35)
      const throttle = Number(st.throttle_pct) || 0;
      if (throttle > 78) {
        const length = 4 + (throttle - 78) * 0.35;
        const singleEngine = String(entity.type || "").toUpperCase().includes("F-35");
        const sides = singleEngine ? [0] : [-0.8, 0.8];
        const plumes = sides.map((side) => ({
          a: vec(side, 0, 8.6),
          b: vec(side, 0, 8.6 + length),
          kind: "engine",
        }));
        for (const seg of transformSegments(
          plumes, aircraft, Number(st.bank_deg) || 0,
          Number(st.pitch_deg) || 0, yaw,
        )) {
          line3D(ctx, seg.a, seg.b, basis, w, h, fov,
            { color: "rgba(255,175,80,.8)", width: 1.4, glow: 8, alpha: .9 }, 0.08);
        }
      }
    }

    // sensor framing
    ctx.save();
    ctx.strokeStyle = "rgba(94,215,255,.2)";
    ctx.lineWidth = 1;
    const m = 12; const arm = 26;
    ctx.beginPath();
    ctx.moveTo(m, m + arm); ctx.lineTo(m, m); ctx.lineTo(m + arm, m);
    ctx.moveTo(w - m - arm, m); ctx.lineTo(w - m, m); ctx.lineTo(w - m, m + arm);
    ctx.moveTo(m, h - m - arm); ctx.lineTo(m, h - m); ctx.lineTo(m + arm, h - m);
    ctx.moveTo(w - m - arm, h - m); ctx.lineTo(w - m, h - m); ctx.lineTo(w - m, h - m + 0);
    ctx.moveTo(w - m - arm, h - m); ctx.lineTo(w - m, h - m); ctx.lineTo(w - m, h - m - arm);
    ctx.stroke();
    ctx.fillStyle = "rgba(94,215,255,.45)";
    ctx.font = "8px Courier New, monospace";
    ctx.fillText("SENSOR · LST", m + 4, m + 12);
    ctx.textAlign = "right";
    ctx.fillText("FOV 72° · 30 HZ", w - m - 4, m + 12);
    ctx.textAlign = "left";
    ctx.restore();

    drawHud(ctx, w, h, entity, st, decision);
    drawOscilloscope(ctx, w, h, entity, st);

    // CRT scanlines + beam + vignette
    const scan = (performance.now() / 18) % h;
    ctx.fillStyle = "rgba(0,0,0,.16)";
    for (let y = 0; y < h; y += 3) ctx.fillRect(0, y, w, 1);
    const beam = ctx.createLinearGradient(0, scan - 20, 0, scan + 20);
    beam.addColorStop(0, "rgba(109,255,166,0)");
    beam.addColorStop(0.5, "rgba(109,255,166,.05)");
    beam.addColorStop(1, "rgba(109,255,166,0)");
    ctx.fillStyle = beam;
    ctx.fillRect(0, scan - 20, w, 40);
    const vignette = ctx.createRadialGradient(w / 2, h / 2, h * 0.32, w / 2, h / 2, h * 0.86);
    vignette.addColorStop(0, "rgba(0,0,0,0)");
    vignette.addColorStop(1, "rgba(0,0,0,.68)");
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, w, h);
  }

  function drawOscilloscope(ctx, w, h, entity, st) {
    const history = state.scene.scopeHistory || (state.scene.scopeHistory = []);
    const lineup = Number(st.lineup_m) || 0;
    const glide = Number(st.glideslope_error_deg) || 0;
    const approach = entity && ["FINAL", "APPROACH", "GROOVE"].includes(entity.phase);
    const scopeKey = approach ? `${entity.aircraft_id}:${state.scene.session || 0}` : null;
    if (state.scene.scopeKey !== scopeKey) {
      state.scene.scopeKey = scopeKey;
      state.scene.scopeLast = null;
      history.length = 0;
    }
    if (approach) {
      const last = state.scene.scopeLast;
      if (!last || last.x !== lineup || last.y !== glide) {
        state.scene.scopeLast = { x: lineup, y: glide };
        history.push({ x: lineup, y: glide });
        if (history.length > 140) history.shift();
      }
    }
    const sw = 236; const sh = 62;
    const sx = w / 2 - sw / 2; const sy = h - 128;
    ctx.save();
    ctx.fillStyle = "rgba(0,10,5,.82)";
    ctx.fillRect(sx, sy, sw, sh);
    ctx.strokeStyle = "rgba(109,255,166,.32)";
    ctx.strokeRect(sx, sy, sw, sh);
    if (history.length > 1) {
      ctx.strokeStyle = "rgba(125,255,176,.9)";
      ctx.shadowColor = "rgba(125,255,176,.8)";
      ctx.shadowBlur = 7;
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      history.forEach((point, index) => {
        const px = sx + clamp((point.x + 6) / 12, 0, 1) * sw;
        const py = sy + sh / 2 - clamp(point.y / 0.7, -1, 1) * (sh / 2 - 6);
        if (index === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.stroke();
      ctx.shadowBlur = 0;
    }
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.font = "8px Courier New, monospace";
    ctx.fillText("OSC · GLIDE / LINEUP", sx + 6, sy + 10);
    ctx.fillStyle = "rgba(125,255,176,.9)";
    ctx.fillText(
      `G ${glide >= 0 ? "+" : ""}${glide.toFixed(2)}°  L ${lineup >= 0 ? "+" : ""}${lineup.toFixed(1)} m`,
      sx + 6, sy + sh - 6,
    );
    ctx.restore();
  }


  function drawHeadingTape(ctx, w, heading) {
    const tapeW = Math.min(w * 0.5, 350);
    const x = (w - tapeW) / 2;
    const y = 14;
    ctx.fillStyle = "rgba(2,10,14,.62)";
    ctx.fillRect(x, y, tapeW, 24);
    ctx.strokeStyle = "rgba(94,215,255,.35)";
    ctx.strokeRect(x, y, tapeW, 24);
    ctx.font = "10px Courier New, monospace";
    ctx.textAlign = "center";
    const pxDeg = tapeW / 80;
    for (let delta = -40; delta <= 40; delta += 10) {
      const hdg = (Math.round(heading / 10) * 10 + delta + 360) % 360;
      const px = w / 2 + delta * pxDeg;
      if (px < x + 4 || px > x + tapeW - 4) continue;
      const major = delta % 20 === 0;
      ctx.strokeStyle = "rgba(94,215,255,.5)";
      ctx.beginPath();
      ctx.moveTo(px, y + 1);
      ctx.lineTo(px, y + (major ? 8 : 4));
      ctx.stroke();
      if (major) {
        ctx.fillStyle = "rgba(180,235,255,.85)";
        ctx.fillText(String(hdg).padStart(3, "0"), px, y + 20);
      }
    }
    ctx.fillStyle = "rgba(94,215,255,.95)";
    ctx.beginPath();
    ctx.moveTo(w / 2, y + 24);
    ctx.lineTo(w / 2 - 6, y + 30);
    ctx.lineTo(w / 2 + 6, y + 30);
    ctx.closePath();
    ctx.fill();
    ctx.textAlign = "left";
  }

  function drawTape(ctx, x, y, w, h, value, step, label) {
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, "rgba(2,10,14,.66)");
    grad.addColorStop(1, "rgba(2,10,14,.25)");
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = "rgba(94,215,255,.22)";
    ctx.strokeRect(x, y, w, h);
    const cy = y + h / 2;
    const base = Math.round(value / step) * step;
    ctx.textAlign = "center";
    ctx.font = "9px Courier New, monospace";
    for (let i = -2; i <= 2; i += 1) {
      if (i === 0) continue;
      const py = cy - i * (h / 5);
      ctx.strokeStyle = "rgba(94,215,255,.28)";
      ctx.beginPath();
      ctx.moveTo(x + 3, py);
      ctx.lineTo(x + w - 7, py);
      ctx.stroke();
      ctx.fillStyle = "rgba(170,225,245,.6)";
      ctx.fillText(String(base + i * step), x + w / 2, py - 3);
    }
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.fillText(label, x + w / 2, y + 13);
    ctx.fillStyle = "rgba(2,12,16,.97)";
    ctx.fillRect(x + 2, cy - 15, w - 4, 30);
    ctx.strokeStyle = "rgba(94,215,255,.9)";
    ctx.strokeRect(x + 2, cy - 15, w - 4, 30);
    ctx.fillStyle = "rgba(210,245,255,1)";
    ctx.font = "700 18px Courier New, monospace";
    ctx.fillText(String(Math.round(value)), x + w / 2, cy + 6);
    ctx.textAlign = "left";
  }

  function drawBar(ctx, x, y, w, value, label) {
    ctx.font = "9px Courier New, monospace";
    ctx.fillStyle = "rgba(170,225,245,.65)";
    ctx.fillText(`${label} ${Math.round(value)}%`, x, y - 4);
    ctx.fillStyle = "rgba(94,215,255,.12)";
    ctx.fillRect(x, y, w, 6);
    ctx.fillStyle = "rgba(94,215,255,.68)";
    ctx.fillRect(x, y, w * clamp(value / 100, 0, 1), 6);
    ctx.strokeStyle = "rgba(94,215,255,.28)";
    ctx.strokeRect(x, y, w, 6);
  }

  function drawHud(ctx, w, h, entity, st, decision) {
    if (!entity) {
      ctx.fillStyle = "rgba(140,200,220,.6)";
      ctx.font = "13px Courier New, monospace";
      ctx.textAlign = "center";
      ctx.fillText("选择左侧实体以接入三维态势", w / 2, h / 2);
      ctx.textAlign = "left";
      return;
    }
    const heading = Number(st.heading_deg) || 0;
    const speed = Number(st.speed_kt) || 0;
    const alt = Number(st.alt_ft) || 0;
    const pitch = Number(st.pitch_deg) || 0;
    const bank = Number(st.bank_deg) || 0;
    const throttle = Number(st.throttle_pct) || 0;
    const fuel = Number(st.fuel_pct) || 0;
    const aoa = Number(st.aoa_deg) || 0;
    const g = Number(st.g) || 0;

    drawHeadingTape(ctx, w, heading);

    const panelY = 52;
    ctx.fillStyle = "rgba(2,10,14,.55)";
    ctx.fillRect(14, panelY, 270, 64);
    ctx.strokeStyle = "rgba(94,215,255,.22)";
    ctx.strokeRect(14, panelY, 270, 64);
    ctx.fillStyle = "rgba(210,245,255,.95)";
    ctx.font = "700 15px Courier New, monospace";
    ctx.fillText(`${entity.type || "—"} · ${entity.callsign || "—"}`, 22, panelY + 21);
    ctx.fillStyle = "rgba(140,200,220,.7)";
    ctx.font = "10px Courier New, monospace";
    ctx.fillText(
      `${entity.mission_id || "—"} ${zh(MISSION_TYPE_ZH, entity.mission_type)} · ${zh(PHASE_ZH, entity.phase)}`,
      22, panelY + 38,
    );
    ctx.fillStyle = "rgba(140,200,220,.5)";
    ctx.font = "9px Courier New, monospace";
    ctx.fillText(
      `升降 ${fmt(st.vsi_fpm)} 英尺/分 · 挂载 ${st.loadout || "—"}`,
      22, panelY + 54,
    );

    const dColor = decision.wave ? "rgba(255,93,93,.98)" : "rgba(109,255,166,.95)";
    const bw = Math.min(170, w * 0.28);
    const bx = w - bw - 16;
    ctx.fillStyle = "rgba(2,10,14,.6)";
    ctx.fillRect(bx, panelY, bw, 44);
    ctx.strokeStyle = dColor;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(bx, panelY, bw, 44);
    ctx.fillStyle = dColor;
    ctx.font = "700 20px Courier New, monospace";
    ctx.textAlign = "center";
    ctx.fillText(decision.label, bx + bw / 2, panelY + 29);
    ctx.textAlign = "left";

    const tapeTop = 132;
    const tapeH = Math.max(150, Math.min(h - 330, 380));
    drawTape(ctx, 16, tapeTop, 72, tapeH, speed, 20, "空速 KT");
    drawTape(ctx, w - 88, tapeTop, 72, tapeH, alt, 200, "高度 FT");

    const cx = w / 2;

    drawBar(ctx, 16, h - 118, 128, throttle, "油门");
    drawBar(ctx, 16, h - 92, 128, fuel, "燃油");

    const boxW = 148; const boxH = 26;
    [["迎角", `${fmt(aoa, 1)}°`], ["过载", `${fmt(g, 1)} G`]].forEach(
      ([label, value], index) => {
        const bx2 = w - boxW - 16;
        const by = h - 118 + index * 32;
        ctx.fillStyle = "rgba(2,10,14,.55)";
        ctx.fillRect(bx2, by, boxW, boxH);
        ctx.strokeStyle = "rgba(94,215,255,.25)";
        ctx.strokeRect(bx2, by, boxW, boxH);
        ctx.fillStyle = "rgba(190,235,250,.85)";
        ctx.font = "11px Courier New, monospace";
        ctx.fillText(`${label}  ${value}`, bx2 + 12, by + 18);
      },
    );

    ctx.textAlign = "center";
    ctx.font = "10px Courier New, monospace";
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.fillText(
      `俯仰 ${fmt(pitch, 1)}° · 坡度 ${fmt(bank, 1)}° · 航向 ${fmt(heading)}°`,
      cx, h - 54,
    );
    ctx.fillStyle = "rgba(255,193,77,.85)";
    const lso = state.lso[entity.aircraft_id];
    ctx.fillText(lso ? `LSO：${zh(LSO_ZH, lso)}` : "LSO：—", cx, h - 34);
    ctx.textAlign = "left";
  }

  // ------------------------------------------------------------------- boot
  function bindScene(canvas) {
    state.scene.canvas = canvas;
    canvas.addEventListener("pointerdown", (event) => {
      state.scene.dragging = true;
      state.scene.moved = 0;
      state.scene.lastX = event.clientX;
      state.scene.lastY = event.clientY;
      canvas.classList.add("dragging");
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", (event) => {
      if (!state.scene.dragging) return;
      const dx = event.clientX - state.scene.lastX;
      const dy = event.clientY - state.scene.lastY;
      state.scene.moved += Math.abs(dx) + Math.abs(dy);
      state.scene.yaw = clamp(state.scene.yaw - dx * 0.005, -0.9, 0.9);
      state.scene.pitch = clamp(state.scene.pitch + dy * 0.003, -0.2, 0.45);
      state.scene.lastX = event.clientX;
      state.scene.lastY = event.clientY;
    });
    canvas.addEventListener("pointerup", (event) => {
      state.scene.dragging = false;
      canvas.classList.remove("dragging");
      if (state.scene.moved < 5) {
        const rect = canvas.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        const hit = state.scene.hits.find((item) => {
          if (Math.hypot(item.x - x, item.y - y) <= item.r) return true;
          const b = item.box;
          return Boolean(b && x >= b.x0 && x <= b.x1 && y >= b.y0 && y <= b.y1);
        });
        if (hit) selectEntity(hit.id);
      }
    });
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      state.scene.distance = clamp(state.scene.distance + event.deltaY * 0.0008, 0.55, 2.4);
    }, { passive: false });
  }

  function clockTick() {
    const now = new Date();
    $("#clock").textContent =
      `${String(now.getUTCHours()).padStart(2, "0")}:` +
      `${String(now.getUTCMinutes()).padStart(2, "0")}:` +
      `${String(now.getUTCSeconds()).padStart(2, "0")}Z`;
  }

  async function toggleFake() {
    const button = $("#fakeToggle");
    button.disabled = true;
    try {
      const action = state.fake.running ? "stop" : "start";
      const data = await postJSON("/api/ops/fake", {
        action,
        rate: Number($("#fakeRate").value) || 2,
        demo: ($("#demoSelect") && $("#demoSelect").value) || "recovery_cycle",
      });
      state.fake = data.fake;
      state.scene.session = (state.scene.session || 0) + 1;
      await refreshEntities();
      await refreshStats();
      toast(action === "start" ? "固定演示已启动" : "固定演示已停止");
    } catch (err) {
      toast("演示：" + err.message);
    } finally {
      button.disabled = false;
    }
  }

  async function ingestSample(type) {
    const entity = selectedEntity();
    if (!entity) { toast("请先选择实体"); return; }
    const st = selectedState();
    const event = type === "WAVEOFF"
      ? {
        type: "WAVEOFF", source: "LSO", severity: "warning", phase: "FINAL",
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || "P-019", payload: { reason: "LINEUP" },
      }
      : {
        type: "BALL_CALL", source: "SIM", severity: "info", phase: "GROOVE",
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || "P-019",
        payload: {
          glideslope_error_deg: st.glideslope_error_deg || 0,
          lineup_m: st.lineup_m || 0,
          sink_fpm: Math.abs(st.vsi_fpm || 700),
          state: { ...st },
        },
      };
    try {
      await postJSON("/api/ops/ingest", event);
    } catch (err) {
      toast("接入失败：" + err.message);
    }
  }

  async function refreshKeyEvents() {
    try {
      const history = await getJSON("/api/ops/events?key_only=1&limit=80");
      const merged = new Map();
      for (const event of [...(history.events || []), ...state.events]) {
        if (event && event.event_id && isKeyEvent(event)) merged.set(event.event_id, event);
      }
      state.events = [...merged.values()]
        .sort((a, b) => String(b.event_time || "").localeCompare(String(a.event_time || "")))
        .slice(0, 40);
      renderEvents();
    } catch (_err) {
      /* keep existing feed if refresh fails */
    }
  }

  function connect() {
    const source = new EventSource("/api/ops/stream");
    source.onopen = () => {
      $("#sseState").textContent = "已连接";
      $("#sseState").style.color = "var(--green)";
      $("#apiChip").textContent = "API 在线";
      $("#apiChip").className = "chip good";
      refreshKeyEvents();
    };
    source.onerror = () => {
      $("#sseState").textContent = "重连中";
      $("#sseState").style.color = "var(--amber)";
      $("#apiChip").textContent = "API 重试";
      $("#apiChip").className = "chip warn";
    };
    source.onmessage = (message) => {
      try {
        const frame = JSON.parse(message.data);
        if (frame.type === "ops_meta") {
          state.summary = frame.summary;
          state.pipeline = frame.pipeline;
          if (frame.fake) {
            state.fake = { ...state.fake, ...frame.fake };
          }
          renderStats();
        } else if (frame.type === "ops_event") {
          addEvent(frame.event);
          scheduleStatsRefresh();
        }
      } catch (_err) {
        /* ignore malformed frames */
      }
    };
  }

  async function boot() {
    clockTick();
    setInterval(clockTick, 1000);

    const canvas = $("#scene3d");
    bindScene(canvas);

    for (const button of $$("#authoritySeg button")) {
      button.addEventListener("click", () => setAuthority(button.dataset.auth));
    }
    for (const button of $$("#entityFilter button")) {
      button.addEventListener("click", () => {
        state.filter = button.dataset.filter;
        for (const item of $$("#entityFilter button")) {
          item.classList.toggle("active", item === button);
        }
        renderEntities();
      });
    }
    for (const button of $$("#modeSeg button")) {
      button.addEventListener("click", () => setMode(button.dataset.mode));
    }
    for (const button of $$("#opsModeSeg button")) {
      button.addEventListener("click", () => sendCommand(button.dataset.opsmode));
    }
    $("#cmdMove").addEventListener("click", () => {
      const entity = selectedEntity();
      if (!entity) { toast("请先选择实体"); return; }
      sendCommand(entity.phase === "DECK" ? "to_hangar" : "to_deck", entity.aircraft_id);
    });
    $("#weight").addEventListener("input", () => {
      $("#weightVal").textContent = `${Number($("#weight").value).toLocaleString()} 磅`;
      scheduleSimulate();
    });
    $("#wod").addEventListener("input", () => {
      $("#wodVal").textContent = `${Number($("#wod").value)} 节`;
      scheduleSimulate();
    });
    $("#drive").addEventListener("input", () => {
      formatDrive();
      scheduleSimulate();
    });
    $("#cmdClear").addEventListener("click", () => sendCommand("clear"));
    $("#cmdWaveoff").addEventListener("click", () => sendCommand("waveoff"));
    $("#cmdLaunch").addEventListener("click", () => sendCommand("launch"));
    $("#commitLaunch").addEventListener("click", commitLaunch);
    $("#fakeToggle").addEventListener("click", toggleFake);
    $("#ingestBall").addEventListener("click", () => ingestSample("BALL_CALL"));
    $("#ingestWaveoff").addEventListener("click", () => ingestSample("WAVEOFF"));

    setAuthority("observe");
    setMode("steam");

    try {
      const [entities, summary, pipeline, missions, history] = await Promise.all([
        getJSON("/api/ops/entities"),
        getJSON("/api/ops/summary"),
        getJSON("/api/ops/pipeline"),
        getJSON("/api/ops/missions"),
        getJSON("/api/ops/events?key_only=1&limit=80"),
      ]);
      state.entities = entities.entities || [];
      state.opsMode = entities.ops_mode || "auto";
      state.fake = {
        running: Boolean(entities.running),
        rate: state.fake.rate || 0,
        demo: entities.demo || null,
        read_only: entities.read_only !== undefined ? Boolean(entities.read_only) : true,
      };
      state.summary = summary;
      state.pipeline = pipeline;
      state.missions = missions.missions || [];
      state.events = (history.events || []).filter(isKeyEvent).slice(0, 40);
      chooseDefaultEntity();
      renderEntities();
      renderSelected();
      renderStats();
      renderEvents();
      if (state.events.length) {
        const latest = state.events[0];
        const tone = toneOf(latest);
        setAlert(
          `${timeOf(latest.event_time)}Z · ${latest.aircraft_id || "—"} · ` +
          `${zh(EVENT_ZH, latest.type)} · ${detailOf(latest)}`,
          tone === "critical" ? "crit" : (tone === "warning" ? "warn" : ""),
        );
      }
      $("#apiChip").textContent = "API 在线";
      $("#apiChip").className = "chip good";
    } catch (err) {
      $("#apiChip").textContent = "API 离线";
      $("#apiChip").className = "chip crit";
    }

    connect();

    state.entityTimer = setInterval(() => {
      refreshEntities();
    }, 1000);
    state.statsTimer = setInterval(refreshStats, 2500);

    const loop = (timestamp) => {
      if (!loop.last || timestamp - loop.last >= 33) {
        loop.last = timestamp;
        drawScene();
      }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    window.addEventListener("resize", drawScene);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
