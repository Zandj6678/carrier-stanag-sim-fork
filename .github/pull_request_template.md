## 改了什么

- 

## 怎么测试

<!-- 已配置 GitHub Actions CI（.github/workflows/ci.yml）；同时请在本地跑全量 pytest 并贴结果。 -->
- [ ] `python -m pytest -q`（原有 396 个基线用例 + 新增用例全部通过）
- [ ] 前端 JS 改动通过 `node --check`（如涉 Vue 构建，写明 `npm run build`）
- [ ] 手工验证（写清步骤）

## 影响范围

- [ ] 协议 / 消息字段
- [ ] 飞行模型 / CASE I
- [ ] SQLite / 规则 / 状态机
- [ ] REST / SSE 接口
- [ ] 前端 `/ops` / `/`
- [ ] 文档 / README

## 检查清单

- [ ] 新增功能有测试
- [ ] README / docs 已同步
- [ ] 没有提交 `.venv`、`data/*.db`、`.coverage`
- [ ] 固定演示只读逻辑、核心 REST/SSE 契约和事件去重未被破坏
- [ ] 已找至少 1 名组员 Review
