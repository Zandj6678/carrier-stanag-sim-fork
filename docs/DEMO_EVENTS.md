# 固定演示脚本与公开事件建模

`/ops` 不再使用随机事件作为演示数据源。现在提供 3 个固定脚本，事件顺序、飞机、阶段和结果完全确定；每次启动同一脚本得到相同事件序列。

> 建模依据：公开资料中常见的航母舰载机作业事件类别（甲板调度、弹射、报到、球叫、LSO 呼叫、复飞、逃逸复飞、拦阻、甲板异物/冲突、维修异常、近距 CAS 通报）与公开的 LSO 着舰分级术语。  
> 本演示**不重建任何具体事故**，不包含真实部署、战术参数或未公开事故细节；呼号、时间、数值均为合成数据。

## 演示 1：`recovery_cycle`

用途：展示正常“弹射 → 任务 → 着舰 → 回收”的完整闭环。

| 顺序 | 飞机 | 事件 | 阶段 | 公开建模点 |
|---:|---|---|---|---|
| 1 | FA18-112 | `DECK_MOVE` (up) | DECK | 机库/甲板调度 |
| 2 | FA18-112 | `CATAPULT_LAUNCH` | AIRBORNE | 弹射起飞 |
| 3 | FA18-112 | `CHECK_IN` | MARSHAL | 任务报到 |
| 4 | FA18-112 | `BALL_CALL` | FINAL | 球叫/进入五边 |
| 5 | FA18-112 | `LSO_CALL` | FINAL | LSO 呼叫 `ROGER BALL` |
| 6 | FA18-112 | `ARREST` | DECK | 挂索拦阻（wire 3） |
| 7 | FA18-112 | `DECK_MOVE` (down) | HANGAR | 回收后送回机库 |

## 演示 2：`waveoff_bolter`

用途：展示 LSO 复飞、逃逸复飞与再次进近成功。

| 顺序 | 飞机 | 事件 | 阶段 | 公开建模点 |
|---:|---|---|---|---|
| 1 | FA18-116 | `WAVEOFF` | GO_AROUND | 触舰前被 LSO 叫复飞 |
| 2 | FA18-116 | `BALL_CALL` | FINAL | 重新进近 |
| 3 | FA18-116 | `LSO_CALL` (`POWER`) | FINAL | LSO 提示动力 |
| 4 | FA18-116 | `BOLTER` | GO_AROUND | 触舰未挂索，逃逸复飞 |
| 5 | FA18-116 | `BALL_CALL` | FINAL | 再次进近 |
| 6 | FA18-116 | `LSO_CALL` (`ROGER BALL`) | FINAL | 许可球叫 |
| 7 | FA18-116 | `ARREST` | DECK | 挂索拦阻（wire 2） |

## 演示 3：`deck_emergency`

用途：展示甲板异常、弹射 NO-GO、维修异常、再弹射和近距 CAS 风险。

| 顺序 | 飞机 | 事件 | 阶段 | 公开建模点 |
|---:|---|---|---|---|
| 1 | FA18-114 | `DECK_MOVE` (up) | DECK | 维修完成后升甲板 |
| 2 | FA18-114 | `DECK_FOUL` | DECK | 甲板异物 FOD |
| 3 | FA18-114 | `CATAPULT_LAUNCH` (NO-GO) | DECK | 低甲板风/低调压导致弹射中止 |
| 4 | FA18-118 | `MAINT_DISCREPANCY` | MAINT | 维修异常/液压泄漏 |
| 5 | FA18-114 | `CATAPULT_LAUNCH` (GO) | AIRBORNE | 重新弹射 |
| 6 | FA18-114 | `CHECK_IN` | MARSHAL | 任务报到 |
| 7 | FA18-114 | `CAS_BRIEF` | CAS | 友军 180m，触发 `danger_close` |

## 运行方式

前端：`/ops` 右下角“数据总线”里选择演示，点击“启动演示”。

API：

```http
GET /api/ops/demos
POST /api/ops/fake
{"action":"start","rate":2,"demo":"waveoff_bolter"}
```

## 当前状态与只读约束

- 固定演示为**只读回放**：`ScriptedDemoDirector.supports_commands = False`，
  `ScriptedDemoGenerator.read_only = True`。运行期间 `/api/ops/command` 返回
  400（`{"ok":false,"error":...}`），前端起降/许可/复飞等操作按钮禁用。
- 演示停止后 `/api/ops/entities` 返回 `running:false` 和数据库最近状态；此时
  `/api/ops/command` 因演示 feed 未运行同样返回 400。
- 脚本在默认回放器中循环播放直到 `action:"stop"`；再次启动会先停止旧实例并从
  该脚本的固定初始实体状态重新生成，因此同一脚本每次启动的事件顺序可复现。
- `POST /api/ops/fake` 的 `rate` 范围为 0.1–20 事件/秒，非法 `demo` 返回 400；
  `seed` 参数仅为兼容旧调用保留，固定脚本不使用随机种子。
- 前端通过 SSE `/api/ops/stream`、1 秒 `/api/ops/entities` 轮询和 2.5 秒统计轮询
  同步界面；SSE 重连后会重新拉取关键事件并按 `event_id` 去重。
- `SortieDirector` 的托管/手动与队列操作保留在模型和测试层；当前 Web `start_fake`
  只创建 `ScriptedDemoGenerator`，尚未提供手动 `SortieDirector` 的 Web 入口。
