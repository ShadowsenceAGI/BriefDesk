# AI Work Report v3 — 多源开放 CLI 采集与多周期汇报架构

## 1. 架构重塑背景

系统从 v2 的「POPO 单源硬编码原型」升级为 v3 的 **「开放 CLI / MCP 插件化多源采集 + 实体关系图谱 + 跨源任务账本 + 周/月/季/年四级金字塔汇报平台」**，面向所有使用主流办公/研发/知识库开放 CLI 的个人与团队。

## 2. 全网开放 CLI 采集源矩阵（已内置注册与配方）

| 业务域 | 采集源 | 驱动模式 | 能力域 | 实现位置 |
|---|---|---|---|---|
| **国内综合协同 (Tier 0)** | 飞书 `lark-cli`、钉钉 `dws`、企微 `wecom-cli`、网易 `popo-cli` | First-class CLI Adapter | 消息 / 文档 / 任务 / 日历 / 会议 / 日志 | `connectors/adapters/` |
| **研发代码与项目 (Tier 0/1)** | 本地多仓库 `git`、GitHub `gh`、GitLab `glab`、Jira/Confluence `acli`、Linear `linear` | First-class + Declarative JSON Recipe | Commit / PR / MR / Issue / Review | `connectors/adapters/` + `connectors/recipes/` |
| **全球办公与邮件 (Tier 1)** | Google Workspace `gws`、Microsoft 365 `m365`、通用 IMAP `himalaya` | Declarative JSON Recipe | 邮件 / 日历 / 待办 / 文档 | `connectors/recipes/` |
| **知识库与本地轨迹 (Tier 1/2)** | Notion `ntn`、Todoist `td`、Claude Code / Codex 会话日志、本地知识库 `local_kb` | Local + Declarative Recipe | 笔记 / 任务 / 会话产出 / 文档变更 | `connectors/adapters/` + `connectors/recipes/` |
| **长尾无 CLI 软件兜底** | 语雀 / Tapd / WPS 365 / Slack / 自定义 | `MCPBridgeConnector` + `DeclarativeCLIConnector` | 任意 MCP Server / JSON CLI | `connectors/drivers/` |

## 3. 六层解耦技术架构

1. **L0 统一连接器运行时**（`connectors/base.py`、`drivers/`、`registry.py`、`orchestrator.py`）：统一 `BaseConnector` 协议（`probe()` / `pull(window, cursors, config)`），支持零代码 JSON 配方扩展与显式错误分级。
2. **L1 原始暂存与增量水位线**（`raw_records` + `sync_cursors`）：采集与分析解耦，支持按数据源与资源维度记录增量游标，安全支撑跨季/跨年回溯。
3. **L2 语义归一化、实体关系图谱与任务账本**（`pipeline/extractor.py`）：
   - 确定性结构化抽取（零依赖默认运行）+ 可选 OpenAI 兼容 LLM 语义增强（配置 `AI_REPORT_LLM_API_KEY` 自动启用）；
   - 跨源身份对齐（`entity_identity_bindings`）、有向带权实体关系边（`entity_relations`：`OWNS` / `PARTICIPATES_IN` / `SERVES_CUSTOMER` / `COLLABORATES_WITH`）；
   - 跨源统一任务账本（`tasks` + `task_transitions` 状态机）。
4. **L3 多周期金字塔汇总引擎**（`engine/rollup.py` + `engine/aggregator.py`）：支持 **周报 (`weekly`) / 月报 (`monthly`) / 季度报 (`quarterly`) / 年度报 (`annual`)**，产出子周期趋势、来源分布、任务完成率并持久化 `period_rollups`。
5. **L4 质量门禁与图谱查询**（`engine/checker.py` + `engine/graph_query.py`）：SQL 复算校验、去修辞、三层证据回链。
6. **L5 HTTP API 与工作台**（`backend/server.py`）：新增 `/api/connectors/catalog`、`/api/connectors/config`、`/api/connectors/sync`、`/api/graph`、`/api/tasks` 及 `/api/report?type=weekly|monthly|quarterly|annual`。
