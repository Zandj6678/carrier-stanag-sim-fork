# 给 Vue / FastAPI 同学的开发 Prompt

把下面两段分别发给 `Zandj6678`（Vue）和 `xun666-777`（FastAPI）。提交后按文末“审查清单”检查。

## 发送前先发给两人的共同说明

- 仓库（私有）：<https://github.com/johnleebatecoder/carrier-stanag-sim>
- 两位同学已被邀请，请先在 GitHub 接受协作者邀请；如仍看不到仓库，联系组长确认邀请状态。
- 不要基于旧分支开发。先 clone 或 `git checkout main && git pull --ff-only origin main && git fetch origin`，再从最新 `origin/main` 创建自己的功能分支：
  - 已核实远端 `feature/web-api` 和 `feature/ops-ui` **均已存在但停在旧提交 `a5a7a4b`**，不要 `checkout -b` 重名，也不要只在该分支上 `git pull`。
  - `xun666-777`：依次执行 `git fetch origin`、`git checkout feature/web-api`、`git merge --ff-only origin/main`（若已有个人新提交导致非 ff，改用 `git merge origin/main`）
  - `Zandj6678`：依次执行 `git fetch origin`、`git checkout feature/ops-ui`、`git merge --ff-only origin/main`（同上）
  - 同步后先用 `git log --oneline -5` 确认包含最新 `main` 提交再写代码。
- 当前功能基线：`475bce0`（固定演示与逻辑审计修复），README 同步提交 `2c1f883`，CI 添加提交 `07b7c22`（`.github/workflows/ci.yml` 已入库）。开工前务必 pull 最新 `main`。
- 当前基线测试：396 个 pytest 用例全部通过（约 88% 覆盖率），`node --check` 通过。
- 共同红线：核心接口路径、状态码、字段与 SSE 语义不变；3 个固定演示只读逻辑保留；
  演示运行期间前端按钮禁用；事件幂等去重、SSE 与轮询同步正常；不要直接 push `main`。
- `dxm102` 邀请因 GitHub 502 暂未发出，不影响以上两人先按分支开工。

---

## 一、给 FastAPI 同学（`xun666-777`）的 Prompt

```text
项目仓库：https://github.com/johnleebatecoder/carrier-stanag-sim
项目路径：<你本地 clone carrier-stanag-sim 的路径>
分支：feature/web-api（必须先 checkout main、pull --ff-only，再从最新 origin/main 拉出；已有远端分支则先合并最新 main）

任务：把现有 Python 标准库 HTTP 服务（src/carrier_sim/web.py，约 1100 行）迁移为 FastAPI + Uvicorn，保持现有 REST/SSE 接口行为不变。

必须保持不变的核心模块：
- messages.py / config.py / stanag/* / flight/* / bridge.py / scenario.py / demo.py / vsm.py / cucs.py
- ops.py / ops_demos.py（SQLite、规则、状态机、固定演示脚本）
- 不要修改 / 和 /ops 的前端页面逻辑，只负责服务端托管

必须迁移/保留的接口：
- GET / 与静态资源（webui）
- GET /ops 与静态资源（opsui 当前 index.html / console.css / console.js）
- GET /api/meta, /api/latest, /api/replay, /events（SSE）
- POST /api/run, /api/control
- GET /api/ops/summary, /api/ops/entities, /api/ops/events, /api/ops/aircraft,
  /api/ops/pilots, /api/ops/missions, /api/ops/catapult, /api/ops/pipeline,
  /api/ops/stream（SSE）, /api/ops/demos
- POST /api/ops/ingest, /api/ops/fake, /api/ops/catapult/simulate, /api/ops/command

关键行为要求：
1. /api/ops/events 支持 limit、type、source、key_only；key_only=1 只返回关键事件
2. /api/ops/fake 支持 action=start|stop、rate、demo；固定演示为只读，/api/ops/command 在演示模式下返回 400
3. /api/ops/entities 保持现有响应形状：演示运行中返回 running=true、ops_mode、demo、read_only、entities；停止时当前实现返回 running=false、ops_mode、entities（省略 demo/read_only，前端已兼容）。为保持行为不变优先原样保留，或先确认现有测试与前端契约再统一
4. 400 错误格式保持 {"ok":false,"error":"..."}；POST body 上限 8KB；无效 JSON 返回 400
5. SSE 帧格式保持 {"type":"ops_meta",...} / {"type":"ops_event",...} / meta / snapshot；不要重复广播
6. 静态资源禁止路径穿越；/ops 资源路径要能同时服务打包后的 Vue 文件（预留 /ops/assets/* 或动态静态目录）
7. 线程模型：SQLite、ScriptedDemoGenerator、SortieDirector 是同步线程；FastAPI 路由不要把阻塞队列直接卡在事件循环里，SSE 用异步生成器或线程桥接
8. 保留 DashboardApp 的 run/replay/ops 状态语义，不要改变已有测试断言的响应字段

实现要求：
- 新增 src/carrier_sim/api/ 包（app.py, routes_ops.py, routes_dashboard.py, schemas.py, static.py 可自行拆分）
- Pydantic 模型只做请求/响应校验；复杂原始 JSON 字段（ops ingest）可保留 dict
- 使用 FastAPI lifespan 管理后台线程/关闭
- CLI 的 `carrier-sim web` 改为启动 uvicorn；保留 --port/--host/--ops-db 行为
- 更新 pyproject.toml 依赖与 README/项目说明书
- 测试用 TestClient/httpx，迁移并保留原有 test_web.py、test_ops.py 的 HTTP/SSE 覆盖，新增至少 3 个 FastAPI 路由测试
- 全量 pytest 必须通过；不要改前端、不要删除旧 web.py 之前先确认新入口可替代

交付：
- 分支 feature/web-api
- commit 信息 feat(api): migrate web transport to FastAPI
- PR 描述写清：改了什么、测试命令、接口差异（应为无）、遗留风险
- 不要直接 push main
```

---

## 二、给 Vue 同学（`Zandj6678`）的 Prompt

```text
项目仓库：https://github.com/johnleebatecoder/carrier-stanag-sim
项目路径：<你本地 clone carrier-stanag-sim 的路径>
分支：feature/ops-ui（必须先 checkout main、pull --ff-only，再从最新 origin/main 拉出；已有远端分支则先合并最新 main）

任务：把 /ops 多实体控制台改为 Vue 3 + Vite 单文件组件工程，替换当前原生 JS 控制台（src/carrier_sim/opsui/console.js），后端接口保持不变。

技术要求：
- Vue 3 + Vite + <script setup>，建议 TypeScript 或 JS 均可；不要用 CDN 套壳
- 不引入重型 UI 框架；视觉样式复用现有 console.css 的暗色监控风格
- 3D Canvas 渲染逻辑保留为普通模块（src/lib/scene.js），Vue 负责状态、组件和事件，不要把 Canvas 重写成 Vue 响应式
- 构建输出到 src/carrier_sim/opsui/dist，base 路径为 /ops/
- 保留原 / 飞行仪表盘不动

必须实现的功能：
1. 左侧：实体列表、按阶段筛选（全部/进近/空中/甲板/机库/维修）、点击选中、观察/接管切换
2. 中间：3D 态势 Canvas、航母实体面/甲板/舰岛/着舰区/拦阻索/弹射轨道、F/A-18E/F/EA-18G/F-35C 机型线框、其它接触飞机线框、HUD、HANGAR 飞机不显示在甲板
3. 右侧：选中飞机全量数据 + 关键事件流
4. 底部：起降管理（机库/甲板待命/进近回收三队列）、托管/手动按钮、弹射参数、回收战备、数据管线状态
5. 固定演示选择器：调用 GET /api/ops/demos，POST /api/ops/fake {action, rate, demo}；
   演示运行期间显示只读状态并禁用操作按钮（read_only=true）
6. 事件流从 SSE /api/ops/stream 和轮询 /api/ops/entities 同步；SSE 重连后重新拉取关键事件，不能重复事件
7. 切换实体不能改变 SSE 正在推送到其他飞机的状态；操作员选中实体不随事件流自动改变
8. API/SSE 离线时显示离线状态，不崩溃

接口契约：
- GET /api/ops/entities -> {running, ops_mode, demo, read_only, entities:[{aircraft_id,callsign,type,phase,action,state,...}]}
- GET /api/ops/events?key_only=1&limit=80
- GET /api/ops/summary /pipeline /missions /demos
- GET /api/ops/stream -> ops_meta / ops_event
- POST /api/ops/fake
- POST /api/ops/command（演示只读时后端返回 400）

交付：
- Vue 工程源码 + 构建产物；保留必要的无障碍标签
- 更新 README 的 /ops 章节、运行方式和截图
- 运行 npm run build 成功；如有前端测试可加；后端 pytest 保持通过
- 分支 feature/ops-ui；PR 写清组件拆分、构建命令、与旧界面的差异
- 不要直接 push main，不要修改后端 ops.py/web.py（需要接口变化先提 issue/PR）
```

---

## 三、审查清单（他们提交后按这个审）

### FastAPI 审查
- [ ] 所有旧接口路径、状态码、JSON 字段不变
- [ ] SSE 不重复、不阻塞事件循环、断开能回收
- [ ] `/api/ops/fake` 固定演示只读语义和 `/api/ops/demos` 正常
- [ ] 错误统一返回 `{"ok":false,"error":...}`，不泄露堆栈
- [ ] 原有 396 个 pytest 基线用例和新增 FastAPI 测试全部通过（总测试数可大于 396），GitHub Actions CI 通过
- [ ] README / 项目说明书已更新
- [ ] 没有修改核心仿真/数据模块

### Vue 审查
- [ ] 必须是真的 Vue SFC + Vite 构建，不是 CDN 套壳
- [ ] `/ops` 三个页面区域和起降管理都在
- [ ] 固定演示可切换、只读时按钮禁用
- [ ] SSE 重连不丢事件、不重复事件
- [ ] 轮询不能覆盖较新 SSE 状态
- [ ] 3D Canvas 性能正常，切换实体正确
- [ ] 构建产物可被 Python 服务托管
- [ ] 原有 396 个 pytest 基线用例全部通过；`npm run build` 与 `node --check` 通过；GitHub Actions CI 通过
- [ ] 没有把 `node_modules`、`.vite` 缓存提交进仓库
