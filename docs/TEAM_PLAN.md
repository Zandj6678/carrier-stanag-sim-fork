# 五人分工与 Git 协作方案

项目：**CVN-73 航母舰载机起降作业仿真与事件管理系统**

目标：5 人并行开发，按模块拆分、按分支提交、通过 PR 合并到 `main`，保证每个人都可独立演示、每个模块都有测试和文档。

## 1. 角色与模块边界

| 成员 | 角色 | 负责模块 | 主要交付物 | 分支 |
|---|---|---|---|---|
| 成员 1 | 协议与通信 | `messages.py`、`config.py`、`stanag/*`、`transport.py`、`vsm.py`、`cucs.py`、`bridge.py` | STANAG 风格报文编解码、ACK、序列去重、UDP/内存通信、CUCS↔VSM 端到端 | `feature/protocol-comms` |
| 成员 2 | 飞行仿真与 CASE I | `flight/*`、`scenario.py`、`demo.py`、`scenarios/*`、`flightgear/*` | dry-run 质点模型、航母甲板判定、CASE I 五边、LSO 呼叫、复飞/bolter、5 个场景、FlightGear 适配 | `feature/flight-case1` |
| 成员 3 | 数据与事件流水线 | `ops.py`、`data/*`（本地生成）、`tests/test_ops.py` | SQLite 表结构、事件规范化/规则包、弹射模型、`SortieDirector` 状态机、机库/甲板队列、伪事件生成器、实体快照与指令 | `feature/ops-data-pipeline` |
| 成员 4 | Web 服务 / API / 部署 | `web.py`、`cli.py`、`pyproject.toml`、`Makefile`、`tests/test_web.py` | REST/SSE 接口、静态资源服务、`/` 仪表盘与 `/ops` 服务、启动与部署说明、接口测试 | `feature/web-api` |
| 成员 5 | 前端与可视化 | `opsui/*`、`webui/*`、`docs/*.png`、README 界面章节 | 多实体控制台、3D 态势/示波器风格、HUD、起降管理面板、实体数据面板、截图 | `feature/ops-ui` |

### 跨模块接口人

- 成员 1 ↔ 成员 2：`Command` / `StateReport` 字段
- 成员 3 ↔ 成员 4：`/api/ops/*`、SSE 帧、`ops_mode`
- 成员 3 ↔ 成员 5：`entities` 快照、事件 `payload.state`、`DECK_MOVE`、队列字段
- 成员 4 ↔ 成员 5：静态资源路径和 `/ops` 路由

接口变更必须先改 `docs/CONTRACT*.md`，再改代码。

## 2. 共同职责

每位成员都要：

1. 给自己负责的模块补测试（新增功能必须带测试）
2. 修改代码时同步更新 README / 架构文档对应段落
3. 提交前跑 `pytest`（至少跑全量一次再开 PR）
4. 给其他成员的 PR 做至少一次 Review
5. 每周轮换一名 **集成负责人**，负责合并顺序、跑全量测试、更新截图

## 3. Git 工作流

### 初始化（已由组长完成）

```powershell
cd D:\ClaudeWorkspace\carrier-stanag-sim
git status
git log --oneline -5
```

### 分支规范

```text
main                       # 稳定分支，只通过 PR 合并
feature/protocol-comms     # 成员 1
feature/flight-case1       # 成员 2
feature/ops-data-pipeline  # 成员 3
feature/web-api            # 成员 4
feature/ops-ui             # 成员 5
fix/<module>-<issue>       # 临时修复分支
docs/<topic>               # 纯文档分支
```

```powershell
git checkout main
git pull
git checkout -b feature/<your-branch>
# 开发、测试
git add .
git commit -m "feat(ops): add launch queue"
git push -u origin feature/<your-branch>
```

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

- 不允许直接 push `main`
- PR 标题写清模块和目的
- 必须包含：改了什么、怎么测试、影响哪些接口、是否更新 README
- 至少 1 名其他成员 Review
- CI 通过后才能合并
- 合并方式：Squash and merge 或 Merge commit

### 冲突处理

- 先 `git checkout main` → `git pull` → `git checkout feature/...` → `git merge main`
- 只修改自己负责的模块；跨模块字段先同步接口人
- 不要提交 `.venv/`、`data/*.db`、`.coverage`、`__pycache__/`（已在 `.gitignore` 中）

## 3.1 队友首次接入

仓库是 **私有仓库**，组长必须先邀请队友（Settings → Collaborators → Add people，权限选 Write；或让队友把 GitHub 用户名发来）。

队友首次操作：

```powershell
git clone https://github.com/johnleebatecoder/carrier-stanag-sim.git
cd carrier-stanag-sim
git config user.name "你的名字"
git config user.email "你的邮箱"
git checkout feature/<你的分支>     # 分支已存在远端
```

第一次 `git push` 时，Git Credential Manager 会弹出浏览器登录自己的 GitHub 账号；**每个人用自己的账号，不要共用组长的 token**。

### Token 失效要不要紧

- 失效的只是本机 `gh` CLI 的旧 token；已通过 `gh auth login` 重新授权，现在可以正常 push。
- 队友各自登录自己的账号，不受组长 token 影响。
- 如果以后 token 再失效，只影响命令行 push/pull：重新执行 `gh auth login -h github.com`，或在浏览器弹出登录时重新登录即可，仓库内容不会丢。
- 当前 token 缺少 `workflow` scope，只限制推送 `.github/workflows/*.yml`，不影响普通代码提交。

## 4. 五周计划

| 周 | 重点 | 负责 | 里程碑 |
|---|---|---|---|
| 第 1 周 | 需求分析、架构图、协议字段、项目骨架 | 成员 1/2/4 | README + 架构文档 + 基础消息能跑 |
| 第 2 周 | 飞行模型、CASE I、SQLite/规则/状态机 | 成员 2/3 | `demo` 五场景通过，`ops` 测试通过 |
| 第 3 周 | REST/SSE、前端控制台、3D/示波器 HUD | 成员 4/5 | `/ops` 能显示实体、3D、事件、数据 |
| 第 4 周 | 起降管理、托管/手动、机库/甲板队列、角色权限 | 成员 3/4/5 | 手动/托管起降完整演示 |
| 第 5 周 | 测试补齐、截图、手册、演示脚本、答辩 | 全员 | 全量测试通过 + 最终演示 |

## 5. 验收标准

- [ ] `pytest` 全量通过
- [ ] 5 个演示场景结果符合预期
- [ ] `/ops` 可点击切换实体、显示 3D 态势与全量数据
- [ ] 起降管理：托管模式机库→甲板→弹射→回收→机库；手动模式可逐步操作
- [ ] 事件入库 SQLite，可通过 API 查询
- [ ] 伪事件生成器可启停
- [ ] README、架构文档、数据库说明、接口说明齐全
- [ ] 至少一张最终控制台截图
- [ ] 每个成员能讲清自己模块的输入、输出、测试和边界

## 6. 演示分工

- 成员 1：CUCS/VSM 报文与 UDP/内存通信演示
- 成员 2：CASE I 航线、LSO、复飞/bolter/拦阻演示
- 成员 3：SQLite 事件仓、规则包、伪事件生成器、状态机
- 成员 4：REST/SSE、服务启动、数据查询
- 成员 5：`/ops` 多实体界面、3D 态勢、HUD、起降管理
