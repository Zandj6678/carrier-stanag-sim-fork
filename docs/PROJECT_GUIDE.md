# 项目总说明书

项目：**CVN-73 航母舰载机起降作业仿真与事件管理系统**

代码路径：`D:\ClaudeWorkspace\carrier-stanag-sim`

仓库：<https://github.com/johnleebatecoder/carrier-stanag-sim>（私有）  
当前交接基线：代码/功能基线 `2c1f883`（代码审计与固定演示基线 `475bce0`），CI 添加提交 `07b7c22`

完整代码附录：[CODE_APPENDIX.md](CODE_APPENDIX.md)（收录项目代码、配置、测试、场景和 CI 文件，共 51 个）

- 五人分工、GitHub 邀请与分支交接：[TEAM_PLAN.md](TEAM_PLAN.md)
- 固定演示逐事件表：[DEMO_EVENTS.md](DEMO_EVENTS.md)
- Vue / FastAPI 迁移 Prompt 与 PR 审查清单：[VUE_FASTAPI_PROMPTS.md](VUE_FASTAPI_PROMPTS.md)

---

## 1. 项目定位

这是一个**可复现、分层解耦、零第三方运行依赖**的航母舰载机起降作业仿真与事件管理演示系统。它做四件事：

1. **协议验证**：STANAG 4586 风格的 CUCS↔VSM 指令、ACK、状态回传。
2. **流程仿真**：CASE I 航线、LSO 呼叫、拦阻/复飞/逃逸、弹射起飞。
3. **事件管理**：事件规范化、规则包、SQLite 存储、查询、SSE 实时推送、机库/甲板队列管理。
4. **可视化控制台**：多实体选择、3D 矢量态势与示波器风格 HUD、起降管理、实体数据和事件流水。

范围声明：仅为课程/演示/协议验证与流程可视化用途，不是 6-DOF 模拟器，不是认证的 STANAG 实现，也不复刻真实作战系统。

**当前实现形态**：后端是标准库 `web.py` + `ThreadingHTTPServer`，前端是原生 HTML/CSS/JS + Canvas 3D，数据库是 SQLite。`/ops` 已移除随机事件展示，只提供 3 个固定演示脚本只读回放；Vue 3 + Vite 和 FastAPI 的实际代码迁移尚未开始（Prompt 已就绪）。

---

## 2. 技术栈

| 层次 | 技术 | 说明 |
|---|---|---|
| 语言 | Python 3.10+（本机 3.13） | 后端、仿真、数据处理、测试 |
| 标准库 | `asyncio`、`http.server`、`sqlite3`、`queue`、`threading`、`dataclasses`、`json`、`random` | 无第三方运行时依赖 |
| 数据库 | SQLite 单文件 | `data/ops.db` 或 `--ops-db` 指定 |
| Web 服务 | `ThreadingHTTPServer` + REST + SSE | `/` 飞行仪表盘，`/ops` 多实体控制台 |
| 前端 | 原生 HTML / CSS / JavaScript / Canvas 2D | 无 CDN、无构建步骤、离线可用 |
| 3D 渲染 | 自研 Canvas 透视投影 + 画家算法 + 矢量线框 | 航母实体面、飞机线框、目标、FOV 畸变 |
| 测试 | pytest + pytest-cov | 396 个测试，约 88% 覆盖率 |
| CI | GitHub Actions | `.github/workflows/ci.yml`（提交 `07b7c22`）：main push / PR 触发，Python 3.13 安装 `.[dev]` 并跑 pytest |
| 工程 | setuptools、venv、Makefile | `pip install -e ".[dev]"` |

---

## 3. 总体架构

```text
场景 JSON ──► CLI / demo / CUCS
                    │  内部统一 Command（messages.py）
                    ▼
             StanagAdapter（stanag/*）
                    │  信封 JSON
                    ▼
         InMemory / UDP Endpoint（transport.py）
                    │
                    ▼
              VsmService（vsm.py）
                    │
                    ▼
                Bridge（bridge.py）
                    │
          ┌─────────┴──────────┐
          ▼                    ▼
 DryRunFlightModel      FlightGearModel（实验性）
 （CASE I / 甲板判定）        │
          └─────────┬──────────┘
                    ▼
             StateReport / Event
                    │
          ┌─────────┴───────────────┐
          ▼                         ▼
   Web 飞行仪表盘 `/`        `/ops` 事件处理
   （web.py + webui）        （web.py + ops.py + opsui）
                                   │
                                   ▼
                 SQLite 事件仓 / 规则 / SortieDirector / SSE
```

依赖方向：`messages/config → stanag → flight → bridge → vsm/cucs/web/cli`。  
`stanag` 不导入 `flight`，`flight` 不导入 `stanag`；只有 VSM 通过适配器和 Bridge 把两边接起来。

### /ops 数据流

```text
POST /api/ops/ingest 或固定演示 ScriptedDemoGenerator
        │
        ▼
OpsStore.ingest：normalize → enrich → rule pack v3.1 → SQLite（幂等）
        │
        ├── 订阅者回调 → SSE ops_event
        └── 查询接口 summary/events/entities/... → 前端

ScriptedDemoGenerator（当前 Web 演示线程）
        │  循环从 ScriptedDemoDirector 取固定脚本下一事件（只读，supports_commands=False）
        ├── snapshot_entities() → /api/ops/entities（1 秒轮询）
        └── /api/ops/command → 返回 400（固定演示只读）

SortieDirector（模型层架次状态机，测试覆盖）
        └── 具备 auto/manual、升甲板、弹射、许可、复飞等指令能力；
            当前 Web start_fake 不创建它，未作为 Web 交互入口开放
```

---

## 4. 目录与文件职责

### 4.1 后端核心 `src/carrier_sim/`

| 文件 | 行数 | 职责 |
|---|---:|---|
| `__init__.py` | 3 | 包版本 |
| `__main__.py` | 5 | `python -m carrier_sim` 入口 |
| `messages.py` | 340 | 统一内部模型：`Command/CommandAck/Event/StateReport` 与枚举，严格 JSON 校验转换 |
| `config.py` | 152 | `SimConfig` 冻结数据类，集中管理甲板、进近、CASE I、LSO 常量 |
| `stanag/constants.py` | 24 | `MessageId`：200 指令、201 ACK、300 状态 |
| `stanag/messages.py` | 154 | `StanagHeader/StanagMessage` 数据类与字段校验 |
| `stanag/codec.py` | 85 | JSON 编解码、UTF-8、最大报文长度 |
| `stanag/adapter.py` | 317 | 内部模型 ↔ STANAG 信封；语义参数校验（每个命令允许哪些键） |
| `flight/model.py` | 36 | `FlightModel` Protocol |
| `flight/carrier.py` | 127 | `CarrierOps`：甲板忙/清、许可申请与拒绝、距离/横向/航向判定 |
| `flight/pattern.py` | 189 | `CaseIPattern` 状态机：INITIAL→BREAK→DOWNWIND→FINAL_TURN→GROOVE |
| `flight/dry_run.py` | 896 | `DryRunFlightModel` 质点飞行、下滑道、localizer、触舰判定、拦阻跑合、LSO 呼叫、复飞 |
| `flight/flightgear.py` | 421 | FlightGear 文本协议编解码与适配模型（实验性，未真实联调） |
| `bridge.py` | 112 | 固定步长推进、`time_scale` 分块、命令分发、事件合并 |
| `transport.py` | 176 | `Endpoint` 协议、内存队列端点、asyncio UDP 端点 |
| `scenario.py` | 184 | 场景 JSON 加载、步骤校验、内置场景路径解析 |
| `demo.py` | 210 | 场景回放引擎、日志格式、结果分类（ARRESTED/GO_AROUND/BOLTER/WAVEOFF/TAKEOFF/CRASH） |
| `vsm.py` | 212 | VSM 服务：报文解析、序列去重、Bridge 调用、遥测节拍 |
| `cucs.py` | 138 | CUCS 客户端：按模拟时间发送场景步骤、收集 ACK/状态 |
| `cli.py` | 161 | 子命令：`demo` / `vsm` / `cucs` / `web`（含 `--ops-db`） |
| `ops.py` | 1295 | SQLite 事件仓、规则包、弹射模型、`SortieDirector` 模型状态机；旧 `FakeEventGenerator` 仅供模型测试保留 |
| `ops_demos.py` | 410 | 3 个固定演示脚本、只读 `ScriptedDemoDirector` 与回放生成器（Web 实际使用） |
| `web.py` | 1133 | `DashboardApp` 运行线程、`/` 仪表盘 API/SSE、`/ops` 固定演示 API/SSE、静态资源 |

### 4.2 前端 `src/carrier_sim/opsui/`

| 文件 | 行数 | 职责 |
|---|---:|---|
| `index.html` | 231 | 控制台结构：左实体/控制权、中 3D 态势、右数据/事件、底部起降管理/战备/数据总线 |
| `console.css` | 366 | 三栏 + 底部网格、面板、实体卡、队列、命令按钮、响应式 |
| `console.js` | 2152 | API 轮询、SSE、实体选择、只读控制、3D 渲染、HUD、起降队列 |

### 4.3 原飞行仪表盘 `src/carrier_sim/webui/`

| 文件 | 职责 |
|---|---|
| `index.html` | 飞行仪表盘 DOM |
| `style.css` | Apple 视觉语言 + 局部 Liquid Glass |
| `app.js` | 运行控制、俯视航迹 Canvas、下滑道/下沉率图表、事件与报文流 |

### 4.4 测试 `tests/`（396 个）

| 文件 | 数量 | 覆盖重点 |
|---|---:|---|
| `test_stanag.py` | 231 | 报文头/信封/编解码/适配器/语义校验/边界值 |
| `test_flight.py` | 46 | 质点模型、甲板许可、拦阻/复飞/坠毁、FG 编解码 |
| `test_pattern.py` | 39 | CASE I 状态迁移、LSO、3/4 NM 门限、异常几何保护 |
| `test_carrier.py` | 14 | 甲板许可状态机、航向回绕 |
| `test_bridge.py` | 9 | 时间缩放、分块、事件合并、参数校验 |
| `test_e2e.py` | 14 | 内存/UDP 端到端、序列去重、非法报文、遥测节拍 |
| `test_ops.py` | 33 | SQLite/规则/弹射/固定演示/状态机一致性/机库队列/托管手动模型/指令/SSE |
| `test_web.py` | 10 | HTTP API、静态资源、暂停恢复、SSE、回放 |
| **合计** | **396** | 全部通过（覆盖率约 88%） |

### 4.5 场景与配置

| 路径 | 职责 |
|---|---|
| `scenarios/nominal_landing.json` | 3 NM 直线进近 → 拦阻 |
| `scenarios/go_around.json` | 进近中复飞 |
| `scenarios/bolter.json` | 未获许可触舰 → bolter |
| `scenarios/catapult_takeoff.json` | 甲板弹射起飞 |
| `scenarios/case1_pattern.json` | INITIAL→BREAK→DOWNWIND→FINAL_TURN→GROOVE |
| `flightgear/carrier_state.xml` | FG 状态输出 XML 映射 |
| `flightgear/carrier_controls.xml` | FG 控制输入 XML 映射 |
| `pyproject.toml` | 包元数据、pytest/coverage 配置、入口脚本 |
| `Makefile` | test/cov/demo/demo-all/web/ops/clean |
| `.github/pull_request_template.md` | PR 检查清单 |
| `.github/workflows/ci.yml` | GitHub Actions 自动测试（Python 3.13 + pytest；首次运行结果待确认） |
| `docs/TEAM_PLAN.md` | 五人分工、分支、五周计划 |
| `docs/architecture.md` | 架构细节 |
| `docs/CONTRACT*.md` | 实现契约 |
| `docs/interop/*` | NATO CAS 公开标准映射与 JSON Schema |
| `docs/ops-console.png` | /ops 最终截图 |

---

## 5. 核心模块实现说明

### 5.1 `messages.py` / `stanag/*`

- `CommandType`：`TAKEOFF/NAV_TO/APPROACH/REQUEST_LANDING/GO_AROUND/SET_SPEED/SET_HEADING/SET_ALTITUDE/RESET/CHECK_IN/ENTER_PATTERN`。
- `StateReport` 包含 `sim_time/mode/x/y/altitude/airspeed/ground_speed/sink_rate/heading_deg/flight_path_deg/throttle/gear_down/flaps_deg/deck_state/clearance/events`。
- `StanagHeader` 校验 `version/cucs_id/vsm_id/vehicle_id/message_id/sequence/timestamp`。
- `StanagAdapter` 把内部命令转成信封，并对每个命令做**精确参数键校验**（缺键、多键、类型错误都拒绝）。
- `codec.py` 限制单 datagram 最大 60,000 字节，非法 UTF-8/JSON 抛 `ProtocolError`。

### 5.2 飞行模型 `flight/dry_run.py`

- 坐标系：航母甲板局部系，`+x` 沿斜角甲板着舰方向，`+y` 左偏，高度 MSL（m）。
- 空中：对速度、航迹角、航向做一阶跟踪；`ground_speed = airspeed - wind_over_deck`。
- 下滑道：3.5°；横向 localizer：`psi = clamp(90 + 0.1*y, 70, 110)`。
- 触舰判定顺序：是否在甲板范围 → 是否有许可 → 下沉率是否超限 → 横向/着舰区 → 挂索判定（最近拦阻索 `wire-N`）→ 否则 bolter。
- 下沉率 > `max_touchdown_sink(4.5)` 为硬着陆风险；> `crash_sink(9.0)` 或落水 → `CRASH`。
- 拦阻后 `rollout_decel = 35 m/s²`（约 3.6g），确保停在 200m 甲板内。
- LSO 呼叫：`roger ball/high/low/lineup left/right/power`，每 2s change-only。
- 3/4 NM 门限：许可缺失、高度误差、横向误差超限 → `WAVEOFF` 进入 `GO_AROUND`。

### 5.3 CASE I `flight/pattern.py`

- 纯状态机，不直接积分动力学；向 `dry_run` 提供阶段目标。
- 阶段：`INITIAL → BREAK（左转 8°/s）→ DOWNWIND（270°, abeam 0.8 NM）→ FINAL_TURN（左转 4°/s）→ GROOVE`。
- `final_turn_expired()`：几何不收敛时防止无限盘旋，强制复飞。
- 关键默认值：初始 2.5 NM / 244m / 180m/s；下风 203m / 70m/s；最终捕获 111m @ 0.8 NM。

### 5.4 协议运行时 `bridge.py / transport.py / vsm.py / cucs.py`

- `Bridge.advance(dt)` 把 `dt*time_scale` 拆成多个 `dt` 步进，合并事件并返回最新状态。
- `VsmService` 按 `sequence` 丢弃重复/乱序命令，非法命令回 `COMMAND_ACK(accepted=false)`。
- 遥测按模拟时间 `telemetry_hz` 节拍发送，事件挂在批次首帧。
- `CucsClient` 根据最新遥测的 `sim_time` 触发场景步骤，因此不依赖墙钟速度。
- `transport.py` 同时提供内存队列对和 asyncio UDP 端点。

### 5.5 数据与事件流水线 `ops.py`

**SQLite 表**

| 表 | 主键 | 内容 |
|---|---|---|
| `events` | `event_id` | 事件时间、来源、类型、严重度、任务/架次/飞机/飞行员/阶段、JSON payload、规则版本 |
| `catapult_runs` | `run_id` | 每次弹射的模式、重量、WOD、驱动参数、末端速度、峰值 G、判定 |
| `dim_aircraft` | `aircraft_id` | 10 架机：型号、中队、状态、燃油、挂载、下一任务、周转时间、故障 |
| `dim_pilots` | `pilot_id` | 8 名飞行员：呼号、军衔、资格、近 30 天、小时数、LSO 通过数、状态 |
| `dim_missions` | `mission_id` | 6 个任务：类型、资产、开始、时长、状态 |
| `rule_packs` | `name` | 5 条规则及版本、开关 |

**规则包 v3.1**

- WAVEOFF/BOLTER/DECK_FOUL/MAINT_DISCREPANCY：`info` 升 `warning`
- ARREST：按下沉率给 `OK`（≤800 fpm）/`OK CUT`
- CAS friendlies ≤300m：`danger_close=true`、`DANGER_CLOSE`
- CATAPULT_LAUNCH：调用弹射模型，写 `decision/end_speed_kt/peak_g/warnings/rule_flags`，并写 `catapult_runs`
- 幂等：同 `event_id` 第二次返回 `duplicate=true`，不重复插入
- 订阅者回调：入库后通知 SSE 广播

**弹射模型 `simulate_catapult`**

- `mode` 仅接受 `steam` 或 `emals`（不区分大小写）；其他值抛 `ValueError`，Web 模拟接口返回 400
- 输入限幅：重量 20k–80k lb、WOD 0–45 kt、压力 2000–5200 PSI、能量 20–140 MJ、行程 70–110 m
- 蒸汽末端速度：`96 + 0.013*pressure + 0.55*wod - 0.0006*(weight-46000) + 0.06*(stroke-95)`
- 电磁末端速度：`118 + 0.22*energy + 0.55*wod - 0.00055*(weight-46000) + 0.05*(stroke-95)`
- 平均纵向加速度：`mean_g = v² / (2*stroke*9.81)`；峰值：`peak_g = 1.08 * mean_g`
- 判定：最低末端 135 kt、最大峰值 4.2g、WOD <20 kt 告警 → 任一告警 `NO-GO`
- **演示级近似，不是弹射器数据**

**`SortieDirector` 状态机**

```text
HANGAR ──DECK_MOVE(up)──► DECK_READY ──LAUNCH──► AIRBORNE
                                                   │
                                          CAS / CHECK_IN
                                                   ▼
                                                MARSHAL
                                                   │ BALL_CALL
                                                   ▼
                                                FINAL / GROOVE
                                           ┌───────┼────────┐
                                           ▼       ▼        ▼
                                        ARREST  WAVEOFF   BOLTER
                                           │       │        │
                                           │       └────BALL──┘
                                           ▼
                                          DECK
                                           │ CLEAR_DECK
                                           ▼
                                        HANGAR
```

- 初始状态混合 HANGAR / DECK / AIRBORNE / APPROACH / MAINT
- 托管 `auto_ops=True`：最多 2 架 `DECK_READY`；机库到期自动升甲板；`_launch_free_at` 控制单弹射位 6–12s 间隔；回收后 `CLEAR_DECK` 送回机库
- 手动 `auto_ops=False`：`HANGAR` 与 `DECK_READY` 不自动推进，只能通过指令驱动
- 复飞/逃逸后只允许 `BALL_CALL` 再进近，retries≥2 后强制拦阻，避免无限循环
- 线程安全：`RLock` 保护 `next_event`、`snapshot_entities` 和所有 `force_*` 指令
- 每条事件 `payload.state` 带全量飞机状态与 `phase`，供前端和遥测使用

**指令**

| 指令 | 条件 | 结果 |
|---|---|---|
| `auto` / `manual` | 可写 `SortieDirector` 正在驱动 feed | 切换托管/手动 |
| `to_deck` | HANGAR/MAINT | 升甲板，写 `DECK_MOVE(up)` |
| `to_hangar` | DECK | 送回机库，写 `DECK_MOVE(down)` |
| `launch` | DECK 且 action 在 READY/CLEAR_DECK/HANGAR | 排队到 `_launch_free_at`，下一节拍弹射 |
| `clear` | FINAL/APPROACH/GROOVE | 许可，写 `LSO_CALL(ROGER BALL)` |
| `waveoff` | FINAL/APPROACH/GROOVE | 强制复飞，写 `WAVEOFF`，进入 `GO_AROUND` |

**固定演示 `ops_demos.py`（Web 实际数据源）**

- `DEMO_SCRIPTS` 固定三个脚本：`recovery_cycle`、`waveoff_bolter`、`deck_emergency`。
- `ScriptedDemoDirector` 实现与演示快照兼容的只读接口：`supports_commands=False`、`read_only=True`，按 `_index` 依次产出脚本事件并更新对应实体的阶段/动作/状态补丁。
- `ScriptedDemoGenerator` 独立线程循环调用 `next_event()` → `store.ingest()` → 等待 `1/rate`，默认循环到手动停止；速率和演示参数限制为 0.1–20 事件/秒。
- `OpsStore` 按 `event_id` 幂等入库；广播只依赖 `OpsStore` 订阅者，`start_fake` 不额外注册 `on_event`，避免重复 SSE。
- 旧 `FakeEventGenerator` 仍留在 `ops.py` 仅供模型/状态机测试，不由 Web `start_fake` 调用。

### 5.6 Web 服务 `web.py`

- 单进程 `ThreadingHTTPServer`；`DashboardApp` 管理飞行运行线程、SQLite、固定演示线程、SSE 客户端队列。
- 静态资源表固定白名单，防路径穿越；POST body 上限 8KB。
- 飞行仪表盘：`/api/meta`、`/api/latest`、`/api/run`、`/api/control`、`/api/replay`、`/events`。
- `/ops`：
  - `GET /ops`、`/ops/console.css`、`/ops/console.js`
  - `GET /api/ops/summary|entities|events|aircraft|pilots|missions|catapult|pipeline|demos|stream`
  - `POST /api/ops/ingest|fake|catapult/simulate|command`
  - 其中 `start_fake` 只创建只读 `ScriptedDemoGenerator`；`command` 在演示运行时因只读返回 400，停止时因 feed 未运行返回 400。
- SSE 客户端每连接一个 `Queue(maxsize=256)`，满时丢最旧；15s 无消息发 `: ping`。
- `Cache-Control: no-store`；前端通过 `?v=...` 版本参数避免旧 JS 缓存。

### 5.7 前端 `opsui/console.js`

**状态与数据**

- `state.entities`（实体快照）、`selectedId`、`authority`(observe/control)、`opsMode`、`events`、`summary/pipeline`、`lso`、`scene` 相机/拖拽/命中。
- 1 秒轮询 `/api/ops/entities`；2.5 秒周期刷新统计；SSE 关键事件触发独立的 800ms 防抖刷新（`statsDebounce`，与 2.5 秒 `statsTimer` 分开，避免句柄互覆盖）。SSE 接收 `ops_meta`/`ops_event`。
- 轮询更新 `state.fake` 时保留 `demo`/`read_only`（接口提供新值才覆盖），避免按钮只读状态每秒抖动。
- SSE 事件不会改变 `selectedId`，只有点击实体卡/空中模型才切换。
- 固定演示期间 `running && !read_only` 不成立，前端托管/手动、队列和单机指令按钮禁用。

**3D 矢量渲染**

- 自研投影：`cameraBasis → projectPoint`，fov 72°，径向畸变 `k=1+0.08r²`。
- 相机：跟随选中飞机航向，位于后方 37m、上方约 7m；支持鼠标拖拽环绕和滚轮缩放。
- 世界坐标：航母固定在 `(0,6,-190)`；每架飞机按 `phase + aircraft_id` 分配独立位置；机库飞机隐藏；甲板飞机停在不同停机位。
- 航母：`drawCarrierSolid` 生成实体面（甲板、斜角甲板、舰体侧、舰岛、舰桥、桅杆、升降机），法线光照 + 深度排序填充；`drawDeckWire` 叠加甲板边线、中线、拦阻索、着舰区、弹射轨道、边灯、FLOLS、尾流、CVN-73 标签。
- 飞机：`jetSegments(type, loadout)` 生成矢量线段模型：
  - F/A-18E/F：双垂尾、双发、LEX、翼下挂架
  - EA-18G：F/A-18 机体 + 翼尖/翼下干扰吊舱
  - F-35C：单发、隐身棱线、加大机翼、内埋弹舱
  - 按 `loadout` 追加 A2A 导弹 / A2G 炸弹 / 副油箱 / EW 吊舱
- 绘制顺序：远距空中飞机 → 航母实体面 → 甲板线条/下滑道 → 近距接触飞机 → 选中飞机（带 LOCK 框、拖尾、加力）→ HUD → 示波器嵌入图 → CRT 扫描线/暗角。
- 接触飞机：独立 3D 线框模型，按阶段/编号分布在不同高度、距离、方位；机库不显示；点击模型切换选中。

**HUD**

- 航向带、左侧空速带、右侧高度带、选中飞机信息面板、油门/燃油条、迎角/过载盒、`可着舰/复飞/甲板/机库/待机` 判定、LSO 呼叫。
- 不画背景网格、不画俯仰梯/中心基准线。
- `OSC · GLIDE / LINEUP` 示波器只显示荧光轨迹（无网格）。

**起降管理**

- 顶部显示 `托管/手动` 分段控件，切换调用 `/api/ops/command {action:"auto|manual"}`。
- 三列队列实时渲染：机库（`to_deck`）、甲板待命（`launch`/`to_hangar`）、进近回收（`clear`/`waveoff`）。
- 当前固定演示只读时按钮禁用；仅切到“接管”不会解锁只读演示。`SortieDirector` 可写模式只存在于模型与测试。

**命令与反馈**

- `sendCommand(action, aircraftId)` 统一调用 `/api/ops/command`，更新 `opsMode`、toast、刷新实体。
- 事件流水只收录关键事件：ARREST/WAVEOFF/BOLTER/CATAPULT_LAUNCH/DECK_FOUL/MAINT_DISCREPANCY/CAS_BRIEF(danger close)/DECK_MOVE。

---

## 6. 数据库与 API 摘要

### 6.1 数据库路径

- 默认：`data/ops.db`
- CLI：`carrier-sim web --ops-db data/ops_mgmt.db`
- 测试：`ops_db_path=":memory:"`

### 6.2 `/ops` API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/ops/summary` | 事件总数、按严重度/类型、回收率 |
| GET | `/api/ops/entities` | 10 架机阶段/动作/状态 + `running`/`ops_mode`；运行时另含 `demo`/`read_only` |
| GET | `/api/ops/events?limit=&type=&source=&key_only=` | 事件查询 |
| GET | `/api/ops/aircraft` `/pilots` `/missions` | 维度表 |
| GET | `/api/ops/catapult?limit=` | 弹射运行记录 |
| GET | `/api/ops/pipeline` | 规则包、各表行数 |
| GET | `/api/ops/stream` | SSE：`ops_meta` / `ops_event` |
| POST | `/api/ops/ingest` | 原始事件入库，202 |
| GET | `/api/ops/demos` | 3 个固定演示脚本列表 |
| POST | `/api/ops/fake` | 启停固定演示（`demo` 选择脚本；只读） |
| POST | `/api/ops/catapult/simulate` | 弹射参数仿真；未知 `mode` 返回 400 |
| POST | `/api/ops/command` | 定义动作 `auto/manual/to_deck/to_hangar/launch/clear/waveoff`；当前固定演示只读或未运行均返回 400 |

---

## 7. 测试与质量

- 396 个 pytest 用例，覆盖协议、飞行、CASE I、桥接、端到端、Web、Ops 与固定演示。
- 约 88% 行覆盖率；`node --check src/carrier_sim/opsui/console.js` 通过。
- 回归重点：
  - 模型层复飞/逃逸后禁止直接弹射
  - 模型层机库/甲板队列托管与手动模式
  - 固定演示确定性、只读保护、未知弹射模式拒绝
  - SSE 不重复广播、幂等入库、规则提升、弹射 GO/NO-GO
  - 旧飞行仪表盘与 5 个场景测试保持通过

运行：

```powershell
cd D:\ClaudeWorkspace\carrier-stanag-sim
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest --cov=carrier_sim --cov-report=term-missing
```

---

## 8. 运行与部署

```powershell
# 安装
D:\anaconad\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 启动 Web 服务（同时提供 / 和 /ops）
.\.venv\Scripts\carrier-sim.exe web --port 8081 --ops-db "D:\ClaudeWorkspace\carrier-stanag-sim\data\ops_mgmt.db"

# 打开
# http://127.0.0.1:8081/ops
```

演示场景：

```powershell
.\.venv\Scripts\carrier-sim.exe demo --scenario case1_pattern --log logs\case1_pattern.log
.\.venv\Scripts\carrier-sim.exe demo --scenario nominal_landing
```

---

## 9. 已知限制

- 飞行模型是二维/简化质点，非 6-DOF；无舰体运动、burble、真实拦阻索/弹射器动力学。
- STANAG 报文为公开资料基础上的示意子集，未做互操作性认证。
- FlightGear 仅编解码和适配封装，未完成真实 FG 进程联调。
- `/ops` 的弹射模型、规则阈值、固定演示脚本和 3D 接触机位置为演示数据。
- SQLite 单文件、单进程；高并发/多客户端需换 PostgreSQL/时序库。
- `TELEMETRY` 事件会持续增长，长时间运行需降采样或分区。
- 3D 飞机的线框按 War Thunder 机型特征重建，不是导入游戏资产。

---

## 10. 完整代码位置

- 所有源码、前端、测试、场景、配置、PR 模板和 CI workflow 的完整内容：**[CODE_APPENDIX.md](CODE_APPENDIX.md)**
- 架构细节：[architecture.md](architecture.md)
- 协作分工：[TEAM_PLAN.md](TEAM_PLAN.md)
- 界面截图：[ops-console.png](ops-console.png)
