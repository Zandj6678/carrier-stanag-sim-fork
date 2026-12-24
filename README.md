# CVN-73 航母舰载机起降作业仿真与事件管理系统

仓库名：`carrier-stanag-sim`  
私有仓库：<https://github.com/johnleebatecoder/carrier-stanag-sim>

用 Python 模拟舰载机从机库、弹射、进近、复飞/逃逸到拦阻回收的完整流程，
把过程事件写入 SQLite，并通过 REST/SSE 推送到浏览器控制台，用于课程演示、
协议验证和流程可视化。协议部分用简化的 STANAG 4586 风格报文驱动
CUCS → VSM → 飞行动力学 → 状态回传；核心运行零第三方依赖。

![Carrier Recovery dashboard](docs/dashboard.png)

> **项目边界**：教学/演示级系统，**不是** 6-DOF 模拟器，**不是**认证的
> STANAG 4586 实现，也**不复刻**真实作战系统。报文编号、CASE I 几何、
> LSO 话术、弹射参数与甲板流程均为公开资料基础上的简化近似。

## 项目作用

| 部分 | 作用 |
|---|---|
| 协议与通信 | STANAG 风格 CUCS↔VSM 指令、ACK、状态回传、序列去重 |
| 飞行仿真 | 质点飞行模型、CASE I 航线、LSO、复飞/逃逸/拦阻、甲板许可判定 |
| 弹射模型 | 蒸汽/EMALS 末端速度、峰值 G、GO/NO-GO 判定 |
| 事件管理 | 事件规范化、规则包、SQLite 存储、幂等入库、查询 |
| 固定演示 | 3 个确定性的起降演示脚本（只读回放） |
| Web 控制台 | `/ops` 多实体作业界面：实体选择、3D 态势、HUD、起降队列、事件流 |
| 文档与协作 | 项目说明书、全量代码附录、五人分工、Vue/FastAPI 开发 Prompt |

## 当前状态速览

- **当前状态基线**：功能/文档基线 `2c1f883`（代码审计修复 `475bce0`），
  CI 添加提交 `07b7c22 Create ci.yml`；本次文档更新提交在其之上。
- **当前运行形态**：后端为 Python 标准库 `web.py` + `ThreadingHTTPServer`；
  前端为原生 HTML/CSS/JS + Canvas 3D；数据库为 SQLite。
- **测试结果**：396 个 pytest 用例通过，覆盖率约 88%；
  `node --check src/carrier_sim/opsui/console.js` 通过。
- **`/ops` 演示模式**：3 个固定脚本只读回放；已移除随机事件展示，固定演示
  期间前端操作按钮禁用，后端拒绝手动指令。
- **尚未开始**：Vue 3 + Vite 和 FastAPI 实际代码迁移（Prompt 与审查清单已就绪）。
- **GitHub 协作状态**：已邀请 `xun666-777`、`Zandj6678`；`dxm102` 因 GitHub 502
  暂未发出邀请。自动 CI workflow 已通过 GitHub 网页提交 `07b7c22` 加入
  （此前命令行 token 缺 `workflow` scope）；本文更新时未核实其首次 Actions 运行结果。

## 能做什么

- STANAG 风格指令的编码、校验、ACK、状态回传与序列去重
- 虚拟控制站 CUCS ↔ 车载端 VSM 的 UDP/内存通信
- dry-run 质点飞行模型：弹射起飞、进近、着舰许可、拦阻、bolter、复飞
- **CASE I 简化空间航线**：INITIAL → BREAK → DOWNWIND → FINAL TURN → GROOVE
- LSO 自动呼叫（`roger ball` / `high` / `low` / `lineup` / `power`）与
  3/4 NM waveoff 门限
- 实时 Web 仪表盘：俯视航迹、FLOLS 示意、下滑道剖面、下沉率、事件时间线、
  报文流；Apple 视觉语言 + Liquid Glass 仅用于 chrome
- **`/ops` 多实体作业控制台**：左栏实体选择与控制权、中栏示波器矢量 × 传感器
  FOV 态势（按战争雷霆机型特征重建 F/A-18E/F、EA-18G、F-35C 线框模型）、右栏
  选中飞机全量数据与事件、底部弹射/回收/数据总线；蒸汽/EMALS 弹射模型、SQLite
  事件仓与 REST/SSE 数据接口
- **架次流程与固定演示**：模型层包含 `SortieDirector` 架次状态机（机库 →
  升降调度上甲板 → 弹射 → 任务 → 报到 → 五边 → 拦阻/复飞/逃逸 → 甲板 → 机库）；
  当前 Web `/ops` 只挂载固定演示 `ScriptedDemoDirector`，复飞/逃逸后只会重新进近
- **起降队列展示**：保留机库、甲板待命、进近回收三队列与 `托管/手动` 显示；
  当前 `/ops` 为只读回放，演示期间前端操作按钮禁用，后端也拒绝指令
- **完整飞机状态遥测**：速度、高度、升降率、AoA、过载、油门、燃油、航向、
  俯仰/坡度、挂载、起落架、襟翼、损伤、许可、拦阻索，持续推送到 HUD 与数据面板
- **只读保护与接口契约**：固定演示期间 `/api/ops/command` 返回 400；未启动演示时
  指令接口也返回 400（演示 feed 未运行）。`SortieDirector` 的指令能力由模型测试覆盖
- 5 个确定性场景、396 个 pytest 测试、88% 覆盖率
- FlightGear/JSBSim 文本协议编解码与实验性适配封装（见
  [docs/flightgear.md](docs/flightgear.md)）

## 不能做什么

- 不是 6-DOF 飞行仿真；当前是二维质点 + 简化一阶跟踪模型
- 不模拟舰面 6-DOF 运动、burble/舰艏气流、真实拦阻索跑合与弹射器能量
- 不实现 CASE II/III、ACLS/SPN 进近、LSO 评分体系
- STANAG 报文 ID 与字段是示意性子集，不是标准全文
- FlightGear 模式未在本仓库的开发机上进行真实联调

## 架构

```text
虚拟控制站 CUCS
      │  STANAG 风格报文 / 状态
      ▼
StanagAdapter  ──►  内部统一消息（messages.py）
      │
      ▼
Bridge 桥接层
      │
      ├───────────────┐
      ▼               ▼
DryRunFlightModel   FlightGearAdapter
（dry-run 仿真）     （实验性文本协议）
      │               │
      └───────┬───────┘
              ▼
         状态报告回传
              │
              ▼
虚拟控制站 CUCS / Web 仪表盘（SSE）
```

层次依赖只向下：`messages/config → stanag → flight → bridge → vsm/cucs/web/cli`。
协议层不导入飞行层，飞行层不导入协议层。

## 快速开始

要求 Python 3.10+。推荐使用独立虚拟环境：

```powershell
py -3 -m venv .venv
# 如果本机 py 的 ensurepip 不可用，可换成完整 Python 路径，例如 D:\anaconad\python.exe -m venv .venv

.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

> `make` 在本机未安装；用上面的直接命令即可。Makefile 仍提供给有 GNU make
> 的环境。

跑一个场景：

```powershell
.\.venv\Scripts\python.exe -m carrier_sim demo --scenario case1_pattern --log logs\case1_pattern.log
```

跑五个场景：

```powershell
make demo-all   # 或参考 Makefile 逐条执行
```

## 场景

| 场景 | 初始状态 | 预期结局 | 说明 |
|---|---|---|---|
| `nominal_landing` | 3 NM 五边 | `ARRESTED` | 直线进近、许可、拦阻停在甲板内 |
| `go_around` | 3 NM 五边 | `GO_AROUND` | 中途复飞并爬升 |
| `bolter` | 3 NM 五边 | `BOLTER` | 未获许可触舰，按 bolter/复飞处理 |
| `catapult_takeoff` | 甲板 | `TAKEOFF` | 弹射起飞、爬升 |
| `case1_pattern` | INITIAL | `ARRESTED` | 完整左航线 + LSO + 3/4 NM 门限 |

`case1_pattern` 的航线几何（简化近似，非 NATOPS 数值）：

| 阶段 | 目标 | 高度 | 速度 | 转入条件 |
|---|---|---|---|---|
| INITIAL | 090° | 244 m MSL | 180 m/s | 到达舰尾 |
| BREAK | 左转 8°/s 至 270° | 203 m | 120 m/s | 航向误差 ≤10° |
| DOWNWIND | 270°，正横 0.8 NM | 203 m | 70 m/s | 到达正横 |
| FINAL TURN | 左转 4°/s 至 090° | 111 m | 65 m/s | 航向误差 ≤5° 且 y ≤0.7 NM |
| GROOVE | 3.5° 下滑道/localizer | — | 65 m/s | 触舰/复飞 |

GROOVE 处自动向甲板申请许可；LSO 按偏差发呼叫；3/4 NM 门限若超差或甲板忙
则自动 `WAVEOFF`（结局记为 `WAVEOFF`）。未获许可触舰按 `BOLTER` 处理。

## Web 仪表盘

```powershell
.\.venv\Scripts\python.exe -m carrier_sim web --scenario case1_pattern --port 8080 --time-scale 20
# 打开 http://127.0.0.1:8080
```

- **实时模式**：服务端线程驱动 `Bridge`，通过 SSE 推送快照、事件、ACK 和
  STANAG 风格报文；页面用 EventSource 自动重连。
- **离线回放**：`http://127.0.0.1:8080/?static=1&scenario=case1_pattern&at=130`
  由 `/api/replay` 快速跑完场景并返回完整航迹，无需长连接（也是截图方式）。
  回放页点 Run 会跳转到实时页面并以当前场景/速度启动。
- **控制**：场景选择、1×/5×/20× 速度、Run、Pause/Resume。
- **图表**：下滑道剖面（距离 vs 离甲板高度，3.5° 参考线）与下沉率时间序列，
  单坐标轴、细网格、hover 提示、表格视图；配色用 dataviz 验证器在
  `#ffffff` 与 `#000000` 表面上校验通过。
- **无障碍**：键盘焦点、`aria-live` 状态/事件、图表表格等价视图、降低透明度/
  对比度/动效的回退。

设计边界：Liquid Glass（`backdrop-filter` + 内嵌高光）**只用于**导航、分段控件
和 HUD 芯片；数据卡片、图表和表格是实底内容层。页面无 CDN、无构建步骤、
离线可用。

## 多实体作业控制台 `/ops`

![多实体舰载机作业控制台](docs/ops-console.png)

同一 HTTP 服务同时提供 `/`（飞行仪表盘）和 `/ops`（事件处理）。启动：

```powershell
.\.venv\Scripts\python.exe -m carrier_sim web --port 8080
# 打开 http://127.0.0.1:8080/ops
```

数据流：

```text
raw JSON event → normalize → enrich → rule pack v3.1 → SQLite → REST/SSE → UI
```

- **事件接口**：`POST /api/ops/ingest` 接收任意 JSON 事件，按 `event_id` 幂等；
  返回规则处理后的规范化事件（严重度提升、`rule_flags`、弹射判定等）。
- **查询**：`/api/ops/summary`、`events`（`key_only=1` 仅返回关键事件）、`aircraft`、`pilots`、`missions`、
  `catapult`、`pipeline`。
- **实体快照**：`GET /api/ops/entities` 返回飞机的阶段、动作、全量状态等字段。
  演示运行中返回 `{running, ops_mode, demo, read_only, entities}`；停止后返回
  `{running, ops_mode, entities}`（`demo`/`read_only` 可省略），前端对此做了兼容。
  实体状态在 HTTP 线程与演示线程之间加锁。
- **指令接口现状**：`POST /api/ops/command` 支持的动作名为
  `auto|manual|to_deck|to_hangar|launch|clear|waveoff`，但当前 Web 的演示源是
  只读 `ScriptedDemoDirector`（`supports_commands=False`），因此演示运行时返回
  400，停止时因 feed 未运行也返回 400。`SortieDirector` 的托管/手动和队列指令
  作为模型能力与测试保留，尚未作为 Web 交互演示开放。
- **实时流**：`GET /api/ops/stream` 连接时先发 `ops_meta`，之后每条**成功入库**的事件
  发 `ops_event`（按 `event_id` 幂等去重，重复入库不重复推送）；前端 EventSource
  自动重连，并在重连后补拉关键事件。前端另有 1 秒实体轮询和 2.5 秒统计轮询。
- **固定演示脚本**：`/ops` 已移除随机事件展示，提供 3 个固定脚本：

  | 脚本 ID | 主流程 | 说明 |
  |---|---|---|
  | `recovery_cycle` | 机库 → 升甲板 → 弹射 → 报到 → 球叫 → LSO → 拦阻 → 机库 | 正常完整回收闭环 |
  | `waveoff_bolter` | 复飞 → 再进近 → 逃逸复飞（bolter）→ 再进近 → 拦阻 | LSO 复飞与触舰未挂索逃逸 |
  | `deck_emergency` | 甲板异物 → 弹射 NO-GO → 维修异常 → 重新弹射 → 近距 CAS | 中间包含升甲板、任务报到等衔接事件 |

  事件类型和顺序参考公开的航母作业/LSO 着舰分级事件类别，不重建具体事故；
  完整逐步事件表见 [docs/DEMO_EVENTS.md](docs/DEMO_EVENTS.md)。接口：
  `GET /api/ops/demos`，
  `POST /api/ops/fake {"action":"start|stop","rate":2,"demo":"recovery_cycle"}`。
  脚本默认循环播放直到停止，每次启动同一脚本都从固定初始状态和相同序列开始；
  固定演示为只读回放，运行期间前端操作按钮禁用、后端 `/api/ops/command` 返回 400。
- **弹射模型**：`POST /api/ops/catapult/simulate`，输入蒸汽压力或 EMALS 能量、
  重量、WOD 和 95 m 行程，输出末端速度、峰值 G、GO/NO-GO 与告警。
  **这是演示级简化模型，不是弹射器性能数据。**
- **数据库**：默认 `data/ops.db`，可用 `--ops-db` 指定；首次启动自动建表并写入
  10 架机、8 名飞行员、6 个任务和 5 条规则维度数据。

控制台按多实体作业流程重排，而不是单机事件大屏：

- **左栏：飞行实体与控制权** — 10 架飞机按进近 → 空中 → 甲板 → 机库 → 维修
  排序；每行显示呼号、机型、阶段、速度、高度、燃油。点击任一行即切换 3D 态势、
  HUD 和右侧全量数据；SSE 事件不会抢走操作员的选择。顶部有“全部/进近/空中/
  甲板/机库/维修”过滤。
- **中栏：示波器 × 传感器 FOV 态势** — 纯黑背景，**无背景网格**，只有荧光绿
  矢量线与辉光；**CVN-73 实体航母**（深色实体面 + 荧光矢量边线）包含舰体侧影、
  飞行甲板、斜角甲板、三条
  拦阻索、着舰区框、舰岛/桅杆、升降机、弹射轨道、边灯、FLOLS 与舰尾尾流；
  HUD 有下滑道虚线指向着舰区。广角 FOV 畸变；选中飞机按机型用矢量线框重建
  （F/A-18E/F 双垂尾双发、EA-18G 加干扰吊舱、F-35C 单发隐身外形），挂载以
  矢量吊舱/导弹显示。**其它进近/空中飞机不是平面目标框，而是各自的三维机型
  线框，分布在不同高度、距离和方位**（甲板机停在甲板上）。底部 `OSC · GLIDE /
  LINEUP` 示波器无网格，只保留荧光轨迹；可拖拽旋转、滚轮缩放，点击飞机切换
  实体。HUD 只保留两侧航向/空速/高度带、油门/燃油、迎角/过载和
  `可着舰`/`复飞` 判定，**不再画俯仰梯和穿过飞机的基准线**。
- **右栏：实体数据与事件** — 选中飞机的速度、高度、升降率、AoA、过载、油门、
  燃油、航向、坡度、俯仰、起落架、襟翼、挂载、损伤、许可、拦阻索；下方是关键
  事件流水。固定演示期间许可、复飞、立即弹射等指令按钮保持禁用。
- **底部：起降管理 / 回收战备 / 数据总线** — 展示 `托管 / 手动` 状态和机库、
  甲板待命、进近/回收三列实时队列；队列按钮在固定演示只读模式下禁用。下方保留
  蒸汽/EMALS 弹射参数仿真（该独立参数计算接口可用）及弹射历史；中间是回收/战备
  聚合，右侧是 API/SQLite/SSE/固定演示选择器/规则包状态。

只有关键可执行事件（拦阻、复飞、逃逸、弹射、甲板调度、甲板冲突、维修、近距离
CAS）进入事件流水；`BALL_CALL`/`LSO_CALL`/`CHECK_IN`/`TELEMETRY` 只驱动状态和 HUD。

## 协议子集

JSON 报文（单 UDP datagram，≤60 000 字节）：

```json
{
  "header": {
    "version": "0.1", "cucs_id": 1, "vsm_id": 1, "vehicle_id": 101,
    "message_id": 200, "sequence": 7, "timestamp": 1765000000.25
  },
  "payload": { "command": "REQUEST_LANDING", "params": {}, "sequence": 7 }
}
```

| message_id | 类型 |
|---|---|
| 200 | `MISSION_COMMAND` |
| 201 | `COMMAND_ACK` |
| 300 | `VEHICLE_STATE` |

指令：`TAKEOFF` `NAV_TO` `APPROACH` `REQUEST_LANDING` `GO_AROUND` `SET_SPEED`
`SET_HEADING` `SET_ALTITUDE` `RESET` `CHECK_IN` `ENTER_PATTERN`。

状态字段：`sim_time, mode, x, y, altitude, airspeed, ground_speed, sink_rate,
heading_deg, flight_path_deg, throttle, gear_down, flaps_deg, deck_state,
clearance, events`。

VSM 丢弃重复/乱序指令（按 `sequence`）；非法载荷回 ACK `accepted=false`。
**所有编号与字段都是示意性子集，不要用于真实系统互操作。**

## FlightGear / JSBSim

文本 generic-protocol 适配：11 字段状态行、6 字段控制行，配套
`flightgear/carrier_state.xml` 与 `flightgear/carrier_controls.xml`。详见
[docs/flightgear.md](docs/flightgear.md)。

当前状态：**编解码与封装有测试；真实 FG 进程联调和 UDP 接线未包含**。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=carrier_sim --cov-report=term-missing
```

当前结果：**396 passed，88% 覆盖率**。覆盖协议编解码/校验、序列处理、飞行
状态机、CASE I 阶段与门限、桥接、内存/UDP 端到端、Web HTTP/SSE/回放，以及
SQLite 事件仓、规则包、弹射模型、完整架次一致性、机库/甲板队列与托管/手动
模式、单弹射位顺序起飞、实体快照/操作员指令、遥测状态、`/ops` 静态资源、
SSE 流与重复帧回归。

## 目录

```text
carrier-stanag-sim/
├── src/carrier_sim/
│   ├── messages.py            统一内部消息/状态模型
│   ├── config.py              SimConfig 仿真常量
│   ├── stanag/                报文头、编解码、CUCS↔VSM 适配
│   │   ├── constants.py
│   │   ├── messages.py
│   │   ├── codec.py
│   │   └── adapter.py
│   ├── flight/                dry-run 飞行模型与 CASE I
│   │   ├── model.py           FlightModel 协议
│   │   ├── carrier.py         甲板/拦阻索/许可判定
│   │   ├── pattern.py         CASE I 五边状态机
│   │   ├── dry_run.py         质点飞行与 LSO
│   │   └── flightgear.py      FlightGear 文本协议适配
│   ├── bridge.py              固定步长推进与时间缩放
│   ├── transport.py           内存/UDP Endpoint
│   ├── vsm.py / cucs.py       VSM 服务 / CUCS 客户端
│   ├── scenario.py / demo.py  场景加载 / 回放
│   ├── ops.py                 SQLite 事件仓 / 规则 / 弹射模型 /
│   │                          SortieDirector 状态机（含仅供模型测试的旧生成器）
│   ├── ops_demos.py           3 个固定演示脚本与只读回放器（Web 实际使用）
│   ├── web.py                 HTTP/SSE 服务（/ 与 /ops）
│   ├── webui/                 原飞行仪表盘（HTML/CSS/JS）
│   ├── opsui/                 /ops 多实体作业控制台（HTML/CSS/JS）
│   ├── cli.py / __main__.py   命令行入口
├── tests/                     8 个测试文件（396 例）
├── scenarios/                 5 个 JSON 场景
│   ├── nominal_landing.json
│   ├── go_around.json
│   ├── bolter.json
│   ├── catapult_takeoff.json
│   └── case1_pattern.json
├── flightgear/                FlightGear generic-protocol XML
├── docs/
│   ├── architecture.md        架构说明
│   ├── CONTRACT*.md           协议 / CASE I / Web 契约
│   ├── PROJECT_GUIDE.md       完整项目说明书
│   ├── CODE_APPENDIX.md       全量代码附录
│   ├── DEMO_EVENTS.md         固定演示与公开事件建模
│   ├── VUE_FASTAPI_PROMPTS.md Vue / FastAPI 开发 Prompt
│   ├── TEAM_PLAN.md           五人分工与 Git 协作
│   ├── interop/               NATO CAS 公开映射
│   └── *.png                  控制台截图
├── data/                      ops.db（本地生成，已 gitignore）
├── logs/                      场景运行日志
├── .github/
│   ├── pull_request_template.md  PR 检查清单
│   └── workflows/ci.yml       GitHub Actions：push(main)/PR 安装依赖并跑 pytest
├── pyproject.toml / Makefile
├── README.md / .gitignore
```

## 当前进度与下一步协作

### 已完成

| 工作 | 状态 |
|---|---|
| 协议 / CUCS / VSM / STANAG 风格报文 | ✅ 完成 |
| 飞行仿真 / CASE I / LSO / 复飞 / 逃逸 / 拦阻 | ✅ 完成 |
| SQLite、规则包、弹射模型、事件流水线 | ✅ 完成 |
| `/ops` 多实体控制台和 3D 态势 | ✅ 完成 |
| 固定演示脚本 + 演示 API | ✅ 完成（随机展示已移除，只读回放） |
| 逻辑审计与修复 | ✅ 完成两批 + 固定演示后修复 |
| 项目说明书、代码附录、README、演示事件文档 | ✅ 已同步 |
| Vue / FastAPI 开发 Prompt 与审查清单 | ✅ 已写入 `docs/VUE_FASTAPI_PROMPTS.md` |

### 未开始 / 待处理

| 工作 | 当前状态与负责人 |
|---|---|
| FastAPI 实际代码迁移 | ⬜ 未开始：`xun666-777` → 分支 `feature/web-api` |
| Vue 3 + Vite 实际代码迁移 | ⬜ 未开始：`Zandj6678` → 分支 `feature/ops-ui` |
| GitHub 协作者邀请 | ⚠️ `xun666-777`、`Zandj6678` 已邀请；`dxm102` 因 GitHub 502 未发出，需网络恢复后重试并确认分工 |
| 自动 CI workflow | ✅ 已加入：`.github/workflows/ci.yml`（提交 `07b7c22`，Python 3.13 + pytest，触发于 main push 和 PR）；首次 Actions 运行结果待查看确认 |

### 两人开工步骤（务必先同步最新 main）

> **已核实远端分支现状**：远端 `feature/web-api` 和 `feature/ops-ui` 已存在，
> 但都停在旧提交 `a5a7a4b`。只执行 `git checkout feature/... && git pull`
> 会拉到旧代码，**不够**；必须额外合并最新 `origin/main`。

**`xun666-777`（FastAPI）在自己 clone 中执行：**

```powershell
git clone https://github.com/johnleebatecoder/carrier-stanag-sim.git   # 已 clone 则跳过
cd carrier-stanag-sim
git fetch origin
git checkout main
git pull --ff-only origin main
git checkout feature/web-api
git merge --ff-only origin/main   # 若本地已有自己的未推送提交导致非 ff，改用普通 git merge origin/main
# 开发、测试、push 分支、提 PR
```

**`Zandj6678`（Vue）在自己 clone 中执行：**

```powershell
git fetch origin
git checkout main
git pull --ff-only origin main
git checkout feature/ops-ui
git merge --ff-only origin/main   # 若已有自己的分支提交导致非 ff，改用普通 git merge origin/main
# 开发、npm run build / pytest、push 分支、提 PR
```

- 把 `docs/VUE_FASTAPI_PROMPTS.md` 中对应 Prompt 分别发给两人，不要基于旧分支开发。
- FastAPI 目标：把 `web.py` 迁移到 `src/carrier_sim/api/`，**现有 REST/SSE 接口行为不变**。
- Vue 目标：`/ops` 改成 Vue 3 + Vite，保留现有 3D Canvas 渲染和固定演示。
- 收到 PR 后按 `docs/VUE_FASTAPI_PROMPTS.md` 第三节审查，重点确认：
  核心接口路径/状态码/字段不变；固定演示只读逻辑保留；SSE 不重复、可重连、
  不阻塞事件循环；轮询不覆盖更新近的 SSE 状态；幂等入库与前端事件去重正常；
  原有 396 个测试和新增测试全部通过，`node --check` / `npm run build` 通过。

### 规划中的 Vue + FastAPI 结构

> 当前 `main` 仍是标准库 `web.py` + 原生 JS；以下为 `feature/web-api` 与
> `feature/ops-ui` 分支的演进目标，尚未合并。

```text
ops-vue/                       Vue 3 + Vite 前端工程
├── index.html
├── vite.config.js
├── package.json
└── src/
    ├── App.vue
    ├── main.ts
    ├── composables/useOps.ts     API/SSE/轮询状态
    ├── components/
    │   ├── EntityPanel.vue       左：实体列表/控制权
    │   ├── SceneCanvas.vue       中：Canvas + 3D 场景
    │   ├── DataPanel.vue         右：实体全量数据
    │   ├── EventPanel.vue        右：关键事件
    │   ├── OpsPanel.vue          下：起降管理/队列
    │   ├── RecoveryPanel.vue     下：回收/战备
    │   └── PipelinePanel.vue     下：数据总线
    ├── lib/scene.js              3D 矢量渲染引擎
    └── styles/console.css

src/carrier_sim/
├── api/                       FastAPI 路由层
│   ├── app.py                 FastAPI 实例 / lifespan
│   ├── routes_ops.py          /api/ops/*
│   ├── routes_dashboard.py    /api/*
│   ├── schemas.py             Pydantic 请求/响应模型
│   └── static.py              Vue 构建产物托管
└── opsui/dist/                Vite 构建输出（由 FastAPI 托管到 /ops）
```

## 已知限制

- 时间步 `dt=0.05 s`，桥接层按 `time_scale` 分块推进；不是固定步长积分器
- 拦阻为离散判定（最近拦阻索索引），非索/机动力学
- 甲板静止；风速恒定为 12 m/s 顶风
- CASE I 的转弯半径/高度/速度是为演示调过的近似，不是机型数据
- `/ops` 的弹射模型、规则阈值和固定演示脚本都是演示数据；不含真实弹射器、
  LSO 评分体系或作战规则
- 当前 Web `/ops` 只开放固定演示只读回放，`SortieDirector` 的手动/托管交互未在 Web 中开放
- SQLite 单文件、单进程；高并发/多客户端场景需要换成服务型数据库
- `TELEMETRY` 事件按演示节奏写入 SQLite，长时间运行会持续增长；生产环境应做
  降采样、分区或写入时序库
- Web 服务默认只绑定 `127.0.0.1`，面向本地演示

## 示例日志

```text
# carrier-stanag-sim demo
scenario=case1_pattern initial=initial duration_s=190.0 time_scale=20.0
t=    0.00 EVENT  RESET                  detail=
t=    0.00 EVENT  CHECK_IN               detail=cleared approach
t=    0.00 EVENT  PATTERN_PHASE          detail=INITIAL
t=   27.10 EVENT  PATTERN_PHASE          detail=BREAK
t=   48.40 EVENT  PATTERN_PHASE          detail=DOWNWIND
t=   74.45 EVENT  PATTERN_PHASE          detail=FINAL_TURN
t=  117.65 EVENT  PATTERN_PHASE          detail=GROOVE
t=  117.65 EVENT  CLEARANCE_GRANTED      detail=LSO cleared to land
t=  117.65 EVENT  LSO_CALL               detail=roger ball
t=  147.70 EVENT  TOUCHDOWN_ARRESTED     detail=wire-3
RESULT ARRESTED sim_time=190.00 x=95.9 y=-0.2 alt=20.0
```

## 项目文档与协作

- 完整项目说明书（技术栈/架构/每个模块/每个文件）：[docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)
- 全量代码附录（源文件/前端/测试/场景/配置）：[docs/CODE_APPENDIX.md](docs/CODE_APPENDIX.md)
- 固定演示与公开事件建模：[docs/DEMO_EVENTS.md](docs/DEMO_EVENTS.md)
- Vue / FastAPI 开发 Prompt 与审查清单：[docs/VUE_FASTAPI_PROMPTS.md](docs/VUE_FASTAPI_PROMPTS.md)
- 五人分工、分支与 PR 流程：[docs/TEAM_PLAN.md](docs/TEAM_PLAN.md)

## 设计参考

- Apple Human Interface Guidelines — Materials（Liquid Glass 只用于功能性 chrome）
- dataviz 方法：分类色板、单轴图表、表格等价视图、状态色 + 图标/文字双编码
