# carrier-stanag-sim

一个**可复现、轻量、分层解耦**的航母舰载机起降验证框架：用简化的 STANAG 4586
风格报文驱动 CUCS → VSM → 飞行动力学 → 状态回传，并提供一个零依赖的实时
Web 仪表盘。

![Carrier Recovery dashboard](docs/dashboard.png)

> **范围声明**：本项目是研究/教学用的简化模型，**不是**认证的 STANAG 4586
> 实现，也**不复现**美军真实航母作业。报文编号、CASE I 几何、LSO 话术与
> 甲板流程均为公开资料基础上的简化近似。

## 能做什么

- STANAG 风格指令的编码、校验、ACK、状态回传与序列去重
- 虚拟控制站 CUCS ↔ 车载端 VSM 的 UDP/内存通信
- dry-run 质点飞行模型：弹射起飞、进近、着舰许可、拦阻、bolter、复飞
- **CASE I 简化空间航线**：INITIAL → BREAK → DOWNWIND → FINAL TURN → GROOVE
- LSO 自动呼叫（`roger ball` / `high` / `low` / `lineup` / `power`）与
  3/4 NM waveoff 门限
- 实时 Web 仪表盘：俯视航迹、FLOLS 示意、下滑道剖面、下沉率、事件时间线、
  报文流；Apple 视觉语言 + Liquid Glass 仅用于 chrome
- **`/ops` 多实体作业控制台（Vue 3 + Vite）**：左栏实体选择与控制权、中栏示波器
  矢量 × 传感器 FOV 态势（按战争雷霆机型特征重建 F/A-18E/F、EA-18G、F-35C 线框
  模型）、右栏选中飞机全量数据与事件、底部弹射/回收/数据总线；蒸汽/EMALS 弹射
  模型、SQLite 事件仓与 REST/SSE 数据接口。3D 渲染保留为独立 JavaScript Canvas
  模块，Vue 只负责页面状态与交互。
- **按飞机状态机的完整随机架次**：弹射 → 任务 → 报到 → 五边 → 拦阻/复飞/逃逸
  → 甲板 → 再弹射；复飞/逃逸后只会重新进近，不会直接弹射
- **完整飞机状态遥测**：速度、高度、升降率、AoA、过载、油门、燃油、航向、
  俯仰/坡度、挂载、起落架、襟翼、损伤、许可、拦阻索，持续推送到 HUD 与数据面板
- **操作员控制权**：接管后可对选中飞机下发许可着舰、复飞或立即弹射，命令直接
  改变排序状态机的后续流程
- 5 个确定性场景、381 个 pytest 测试、88% 覆盖率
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

要求 Python 3.10+。本机使用 Conda 的 Python 3.13 建独立环境：

```powershell
# 若系统 py 的 ensurepip 损坏（本机就是），改用：
D:\anaconad\python.exe -m venv .venv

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

`/ops` 前端源码位于 `frontend/`，生产构建输出到 `src/carrier_sim/opsui/`：

```powershell
cd frontend
npm install
npm run dev       # Vite 开发服务，API 代理到 127.0.0.1:8080
npm run build     # 生成 FastAPI/现有 Web 服务可直接提供的 /ops 资源
```

数据流：

```text
raw JSON event → normalize → enrich → rule pack v3.1 → SQLite → REST/SSE → UI
```

- **事件接口**：`POST /api/ops/ingest` 接收任意 JSON 事件，按 `event_id` 幂等；
  返回规则处理后的规范化事件（严重度提升、`rule_flags`、弹射判定等）。
- **查询**：`/api/ops/summary`、`events`、`aircraft`、`pilots`、`missions`、
  `catapult`、`pipeline`。
- **实体快照**：`GET /api/ops/entities` 返回每架飞机的当前阶段与全量状态，供
  左侧实体栏和点击切换使用；飞机状态机在 HTTP 线程与生成线程之间加锁。
- **控制权**：`POST /api/ops/command`，`{"aircraft_id":...,"action":"clear|waveoff|launch"}`。
  只有在“接管”模式下才下发；clear/waveoff 要求目标在进近，launch 要求甲板/维修
  状态，命令会真正改变 `SortieDirector` 的后续流程并写入事件流。
- **实时流**：`GET /api/ops/stream` 先发 `ops_meta`，之后每条**成功入库**的事件
  发 `ops_event`；前端 EventSource 自动重连。
- **伪事件生成器**：`POST /api/ops/fake`，`{"action":"start|stop","rate":2}`。
  它不是独立随机事件，而是 `SortieDirector` 按每架飞机的状态机推进：
  `甲板 → 弹射 → 任务 → CHECK_IN → BALL_CALL → LSO_CALL → 拦阻/复飞/逃逸
  →（复飞 → 再进近）→ 甲板 → 再弹射`。复飞/逃逸后同一架机只能重新进近，
  不会直接弹射；弹射 NO-GO、甲板冲突和维修中断也会按因果顺序重排。
  事件类型包括 `CATAPULT_LAUNCH / CHECK_IN / BALL_CALL / LSO_CALL / WAVEOFF /
  BOLTER / ARREST / CAS_BRIEF / DECK_FOUL / MAINT_DISCREPANCY / TELEMETRY`。
  LSO 呼叫与复飞/逃逸原因由当下下滑道、对正与下沉率决定；放行弹射会清除维修
  故障并加满燃油，飞行遥测持续耗油，复飞时爬升加速；相同随机种子可复现事件序列。
- **FastAPI 对接**：`tests/test_ops_api_contract.py` 校验前端实际消费的全部
  REST/SSE 结构，可直接对 xun 的 FastAPI 服务运行：
  `OPS_API_BASE=http://127.0.0.1:8000 pytest -q tests/test_ops_api_contract.py`。
- **弹射模型**：`POST /api/ops/catapult/simulate`，输入蒸汽压力或 EMALS 能量、
  重量、WOD 和 95 m 行程，输出末端速度、峰值 G、GO/NO-GO 与告警。
  **这是演示级简化模型，不是弹射器性能数据。**
- **数据库**：默认 `data/ops.db`，可用 `--ops-db` 指定；首次启动自动建表并写入
  10 架机、8 名飞行员、6 个任务和 5 条规则维度数据。

控制台按多实体作业流程重排，而不是单机事件大屏：

- **左栏：飞行实体与控制权** — 10 架飞机按进近 → 空中 → 甲板 → 维修排序；
  每行显示呼号、机型、阶段、速度、高度、燃油。点击任一行即切换 3D 态势、HUD
  和右侧全量数据；SSE 事件不会抢走操作员的选择。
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
  事件流水。观察模式下指令按钮锁定；切到“接管”后可下发许可着舰、下令复飞或
  立即弹射。
- **底部：作业条** — 弹射控制（蒸汽/EMALS + 实时末端速度/峰值 G/判定）、回收/
  战备聚合、数据总线（API/SQLite/SSE/伪事件流/规则包）。

只有关键可执行事件（拦阻、复飞、逃逸、弹射、甲板冲突、维修、近距离 CAS）进入
事件流水；`BALL_CALL`/`LSO_CALL`/`CHECK_IN`/`TELEMETRY` 只驱动状态和 HUD。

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

当前结果：**381 passed，88% 覆盖率**。覆盖协议编解码/校验、序列处理、飞行
状态机、CASE I 阶段与门限、桥接、内存/UDP 端到端、Web HTTP/SSE/回放，以及
SQLite 事件仓、规则包、弹射模型、完整架次一致性、实体快照/操作员指令、遥测
状态、`/ops` 静态资源、SSE 流与重复帧回归。

## 目录

```text
src/carrier_sim/
  messages.py config.py
  stanag/        constants messages codec adapter
  flight/        model carrier dry_run pattern flightgear
  bridge.py transport.py scenario.py demo.py vsm.py cucs.py
  ops.py          SQLite 事件仓 / 规则包 / 弹射模型 / 架次状态机 / 遥测 / 指令
  web.py
  webui/          index.html style.css app.js（飞行仪表盘）
  opsui/          index.html assets/（Vue 构建产物）
                 console.css console.js（旧版兼容资源）
  cli.py __main__.py
frontend/         Vue 3 + Vite 的 /ops 前端源码
  src/components/ 实体栏、场景、数据、事件、底部作业条
  src/composables/ useOpsStore.js（REST/SSE/控制权/指令状态）
  src/scene/      OpsScene.js（独立 JavaScript Canvas 渲染模块）
  src/services/   opsApi.js
  src/utils/      format.js
tests/           8 个测试文件
scenarios/       5 个 JSON 场景
data/            ops.db（首次运行生成）
docs/            architecture.md flightgear.md dashboard.png
                 ops-console.png 设计契约
flightgear/      FlightGear generic-protocol XML
logs/            各场景运行日志 + sample_run.log
```

## 已知限制

- 时间步 `dt=0.05 s`，桥接层按 `time_scale` 分块推进；不是固定步长积分器
- 拦阻为离散判定（最近拦阻索索引），非索/机动力学
- 甲板静止；风速恒定为 12 m/s 顶风
- CASE I 的转弯半径/高度/速度是为演示调过的近似，不是机型数据
- `/ops` 的弹射模型、规则阈值和伪事件生成器都是演示数据；不含真实弹射器、
  LSO 评分体系或作战规则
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

## 设计参考

- Apple Human Interface Guidelines — Materials（Liquid Glass 只用于功能性 chrome）
- dataviz 方法：分类色板、单轴图表、表格等价视图、状态色 + 图标/文字双编码
