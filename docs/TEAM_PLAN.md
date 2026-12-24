# 五人分工与 Git 协作方案

项目：**CVN-73 航母舰载机起降作业仿真与事件管理系统**  
私有仓库：<https://github.com/johnleebatecoder/carrier-stanag-sim>

目标：5 人并行开发，按模块拆分、按分支提交、通过 PR 合并到 `main`，保证每个人都可独立演示、每个模块都有测试和文档。

## 0. 当前交接状态（2026-12-24）

### 已完成基线

- 当前交接基线：功能/文档基线 `2c1f883`，代码审计提交 `475bce0`；CI workflow 已于 `07b7c22` 加入。
- 协议/CUCS/VSM/STANAG 风格报文、飞行仿真/CASE I/LSO/复飞/逃逸/拦阻已完成。
- SQLite、规则包、弹射模型、事件流水线已完成；`/ops` 多实体控制台和 3D 态势已完成。
- 固定演示脚本 + 演示 API 已完成：3 个固定脚本只读回放，随机事件展示已移除，固定演示期间操作按钮禁用。
- 逻辑审计已完成两批及固定演示后修复。
- **测试基线**：396 个 pytest 全部通过，覆盖率约 88%；`node --check console.js` 通过。
- 项目说明书、全量代码附录、README 已同步；开发 Prompt 在 `docs/VUE_FASTAPI_PROMPTS.md`。

### 未完成与风险项

| 事项 | 当前状态 |
|---|---|
| FastAPI 实际代码迁移 | 未开始。`xun666-777` → `feature/web-api`（已邀请） |
| Vue / `/ops` 实际代码迁移 | 未开始。`Zandj6678` → `feature/ops-ui`（已邀请） |
| `dxm102` 邀请 | 因 GitHub 502 未发出；网络恢复后重新发送，具体模块分工由组长确认后再分配分支 |
| 自动 CI workflow | ✅ 已加入 `.github/workflows/ci.yml`（提交 `07b7c22`：main push 和 PR 触发，Python 3.13 安装 `.[dev]` 后运行 pytest）。此前因 token 缺 `workflow` scope 未通过 git push，后由 GitHub 网页创建；首次 Actions 运行状态待在 Actions 页确认 |

> 当前 `main` 仍是标准库 `web.py` + `ThreadingHTTPServer` 和原生 HTML/CSS/JS + Canvas。
> Vue 和 FastAPI 目录结构都是迁移目标，不要误以为已经合并。

---

## 1. 角色与模块边界

| 成员 / GitHub | 角色 | 负责模块 | 主要交付物 | 分支 |
|---|---|---|---|---|
| 成员 1 | 协议与通信 | `messages.py`、`config.py`、`stanag/*`、`transport.py`、`vsm.py`、`cucs.py`、`bridge.py` | STANAG 风格报文编解码、ACK、序列去重、UDP/内存通信、CUCS↔VSM 端到端 | `feature/protocol-comms` |
| 成员 2 | 飞行仿真与 CASE I | `flight/*`、`scenario.py`、`demo.py`、`scenarios/*`、`flightgear/*` | dry-run 质点模型、航母甲板判定、CASE I 五边、LSO 呼叫、复飞/bolter、5 个场景、FlightGear 适配 | `feature/flight-case1` |
| 成员 3 | 数据与事件流水线 | `ops.py`、`ops_demos.py`、`data/*`（本地生成）、`tests/test_ops.py` | SQLite 表结构、事件规范化/规则包、弹射模型、`SortieDirector` 模型状态机、固定演示脚本与只读回放器 | `feature/ops-data-pipeline` |
| `xun666-777` | Web 服务 / FastAPI / API | `web.py`、后续 `src/carrier_sim/api/*`、`cli.py`、`pyproject.toml`、`tests/test_web.py` | 将 `web.py` 迁移到 FastAPI（目标结构在 `src/carrier_sim/api/`），保持现有 REST/SSE 接口行为不变 | `feature/web-api` |
| `Zandj6678` | 前端 / Vue 与可视化 | `opsui/*`、后续 Vue 工程源码、3D Canvas 模块、界面文档与截图 | 将 `/ops` 改造成 Vue 3 + Vite，保留 3D Canvas、固定演示选择与只读逻辑、HUD 和队列 | `feature/ops-ui` |
| `dxm102` | 待确认 | 待组长确认分工后再分配 | 先完成仓库协作者邀请与账号接入 | 待分配 |

### 跨模块接口人

- 成员 1 ↔ 成员 2：`Command` / `StateReport` 字段
- 数据流水线负责人 ↔ `xun666-777`：`/api/ops/*`、SSE 帧、SQLite 与只读演示状态
- 数据流水线负责人 ↔ `Zandj6678`：`entities` 快照、事件 `payload.state`、固定演示字段、队列字段
- `xun666-777` ↔ `Zandj6678`：静态资源路径、`/ops` 路由、`/ops/assets/*` 构建产物托管、CORS（若开发期跨端口）

接口变更必须先改 `docs/CONTRACT*.md`，再改代码；FastAPI 和 Vue 迁移默认**不改变核心接口契约**。

---

## 2. 共同职责

每位成员都要：

1. 给自己负责的模块补测试（新增功能必须带测试）。
2. 修改代码时同步更新 README / 架构文档对应段落。
3. 提交前跑全量 `pytest`（当前 396 个基线用例必须全过，新增用例也必须全过）。
4. 给其他成员的 PR 做至少一次 Review。
5. 按任务约定轮换集成负责人，负责合并顺序、跑全量测试、更新截图和文档。

---

## 3. Git 工作流

### 分支规范

```text
main                       # 稳定分支，只通过 PR 合并
feature/web-api            # xun666-777：FastAPI 迁移
feature/ops-ui             # Zandj6678：Vue / /ops 迁移
feature/protocol-comms     # 协议与通信（按需）
feature/flight-case1       # 飞行仿真（按需）
feature/ops-data-pipeline  # 数据与固定演示（按需）
fix/<module>-<issue>       # 临时修复分支
docs/<topic>               # 纯文档分支
```

### 开工前必须做的同步（不要基于旧分支）

**第一次 clone：**

```powershell
git clone https://github.com/johnleebatecoder/carrier-stanag-sim.git
cd carrier-stanag-sim
git config user.name "你的名字"
git config user.email "你的 GitHub 邮箱"
git checkout main
git pull --ff-only origin main
```

**远端分支现状（已用 `git ls-remote` 核实）**：`feature/web-api` 与
`feature/ops-ui` 都已在远端存在，但指向旧提交 `a5a7a4b`。
因此**不要**只 `git checkout feature/... && git pull`——那只是把旧分支更新到旧远端分支。
必须 fetch 后显式合并 `origin/main`。

**`xun666-777` 同步现有 `feature/web-api` 到最新 main：**

```powershell
git fetch origin
git checkout main
git pull --ff-only origin main
git checkout feature/web-api
# 当前分支在 a5a7a4b 时可直接快进到最新 main；若之后已有个人新提交导致不能 ff，再改用 git merge origin/main
git merge --ff-only origin/main
git log --oneline -5    # 确认包含最新 main 的文档/CI/固定演示提交
```

**`Zandj6678` 同步现有 `feature/ops-ui` 到最新 main：**

```powershell
git fetch origin
git checkout main
git pull --ff-only origin main
git checkout feature/ops-ui
git merge --ff-only origin/main   # 若已有个人新提交导致不能 ff，改用 git merge origin/main
git log --oneline -5
```

日常开发提交：

```powershell
git status
git add <明确修改的文件>
git commit -m "feat(api): migrate web transport to FastAPI"   # 或对应模块的提交信息
git push -u origin feature/<your-branch>
```

> 不要提交 `.venv/`、`data/*.db`、`.coverage`、`__pycache__/`、`node_modules/`、`.vite/`。
> 不要直接 push `main`，不要共用组长的 GitHub token。

### Commit 规范

```text
feat(module): 新功能
fix(module): 修复
test(module): 测试
docs(module): 文档
refactor(module): 重构
chore: 构建/配置
```

### PR 合并规则

- 原则上通过 PR 合并，不直接 push `main`。
- PR 标题写清模块和目的；描述必须包含：改了什么、怎么测试、影响哪些接口、是否更新 README。
- 至少 1 名其他成员 Review；按 `docs/VUE_FASTAPI_PROMPTS.md` 的审查清单验收。
- **CI 现状**：`.github/workflows/ci.yml` 已入库（main push 和 PR 触发）。合并前要求本地全量 pytest 通过、在 PR 描述粘贴结果，并确认 GitHub Actions 检查通过；若首次运行因 runner/依赖网络等原因失败，先排查再合并。
- 合并方式：Squash and merge 或 Merge commit。
- 合并顺序建议：先协调 `feature/web-api` 的接口契约和静态目录，再合并 `feature/ops-ui`，避免后端托管路径冲突。Vue 分支在并行开发时保持接口 mock/契约不变，合并前 rebase/merge 最新 `main` 再测一次。

### 冲突处理

- 先 `git checkout main` → `git pull --ff-only origin main` → `git checkout feature/...` → 将最新 `main` merge（或 rebase）进自己的功能分支。
- 只修改自己负责的模块；跨模块字段先同步接口人。
- 解决冲突后重新跑全量 pytest 和前端语法/构建检查。

---

## 4. 账号、协作者与 Token 说明

- 仓库是**私有仓库**。未接受邀请的队友看不到仓库，也无法 push；第一次 push 时 Git Credential Manager 会要求用**各自 GitHub 账号**登录。
- 当前邀请状态：`xun666-777`、`Zandj6678` 已邀请；`dxm102` 因 GitHub 502 未发出。组长在 Settings → Collaborators 页面确认对方已接受（pending 状态下仍无权限）。
- `dxm102` 重邀步骤：GitHub 网络恢复后 → 仓库 **Settings → Collaborators → Add people** → 输入 `dxm102` → 发送邀请，并提醒对方查收邮件/通知接受。不要把个人访问令牌发给他代替邀请。
- 本机 `gh` CLI 的 keyring token 可能失效或缺 scope；这与仓库内容无关。需要恢复时由本人运行：
  `gh auth login -h github.com` 或 `gh auth refresh -h github.com`。
- 当前 `ci.yml` 是通过 GitHub 网页创建的（因此不受当时命令行 token 缺 `workflow` scope 的限制）。今后若用命令行修改 `.github/workflows/*.yml`，推送凭据仍需具备 `workflow` scope，否则改用有权限的账号在网页端编辑。

---

## 5. 五周计划与当前位置

| 周 | 重点 | 状态 |
|---|---|---|
| 第 1 周 | 需求分析、架构图、协议字段、项目骨架 | ✅ 已完成 |
| 第 2 周 | 飞行模型、CASE I、SQLite/规则/状态机 | ✅ 已完成 |
| 第 3 周 | REST/SSE、前端控制台、3D/示波器 HUD | ✅ 已完成（当前为原生 JS + Canvas） |
| 第 4 周 | 起降管理、托管/手动模型、机库/甲板队列、固定演示替代随机流 | ✅ 模型与固定演示完成；Web 当前开放只读固定演示 |
| 第 5 周 | 测试补齐、截图、手册、答辩，以及并行推进 FastAPI/Vue 迁移 | 🚧 文档与测试基线已完成；FastAPI/Vue 迁移未开始 |

---

## 6. 验收标准

### 当前 `main` 基线（已验证）

- [x] 396 个 pytest 用例全量通过，覆盖率约 88%
- [x] 5 个离线场景结果符合预期（`ARRESTED` / `GO_AROUND` / `BOLTER` / `TAKEOFF` / `ARRESTED`）
- [x] `/ops` 可点击切换实体、显示 3D 态势、HUD、队列和全量数据
- [x] 3 个固定演示脚本可选择、启停，事件顺序确定
- [x] `/ops` 不展示随机事件；固定演示只读，运行期间前端操作按钮禁用、后端指令返回 400
- [x] 事件规范化、规则包、SQLite 幂等入库、REST 查询、SSE 推送可用
- [x] README、架构文档、演示事件文档、项目说明书、代码附录齐全
- [x] 有控制台截图（`docs/ops-console.png` 等）

### FastAPI + Vue 迁移 PR 的验收门槛

- [ ] FastAPI 服务保持现有路由、状态码、JSON 字段与 SSE 帧契约
- [ ] 固定演示只读逻辑保留，`/api/ops/demos` 与 `/api/ops/fake` 正常
- [ ] `/ops` 在 Vue 3 + Vite 中保留实体选择、3D Canvas、HUD、三队列、事件流与弹射参数计算
- [ ] 固定演示只读时按钮禁用；SSE 重连、轮询合并、事件去重不回归
- [ ] Vue 构建产物能由 Python/FastAPI 服务正确托管到 `/ops` 和 `/ops/assets/*`
- [ ] 原有 396 个测试和新增测试全部通过；前端构建与语法检查通过
- [ ] README、项目说明书、接口契约与运行命令同步更新
- [ ] 每个成员能讲清自己模块的输入、输出、测试和边界

---

## 7. 演示分工

- 成员 1：CUCS/VSM 报文、ACK、状态回传与 UDP/内存通信演示
- 成员 2：CASE I 航线、LSO、复飞/bolter/拦阻、5 个离线场景演示
- 成员 3：SQLite 事件仓、规则包、幂等入库、固定演示脚本与状态机模型
- `xun666-777`：REST/SSE 服务、FastAPI 迁移、接口一致性测试与启动方式
- `Zandj6678`：`/ops` 多实体界面、3D 态势、HUD、固定演示切换与队列展示
