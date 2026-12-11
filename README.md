# BriefDesk

**自动收集你平时的聊天、文档和工作记录，不用自己翻历史，一键生成各种工作报告。**  
*Automatically collect your daily chats, docs, and work trails locally — and turn them into weekly, monthly, quarterly, or annual reports in one click.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20External%20Deps-brightgreen.svg)](#快速开始)

---

## 为什么做这个工具？

每次到周五写周报、月底写总结、年底写述职，最头疼的往往不是“没干活”，而是**想不起来干了啥**：

- 聊过的事散在飞书、钉钉、企微、微信里
- 写过的方案、纪要躺在本地文件夹和云文档里
- 提交过的代码、提过的 PR 和任务散在 Git、GitHub、Jira 里
- 翻一圈历史记录，拼半天还容易漏掉重要产出，或者把上周没收尾的事忘干净

**BriefDesk 想解决的就是这件事**：平时你照常工作，它帮你把这些零散记录收拢在自己电脑上；要交报告的时候，选个时间范围，直接帮你整理好一份干净、有条理、有据可查的工作报告。

---

## 它能帮你做什么？

- **多处工作记录自动汇总**：通过各平台官方 CLI / MCP 或本地目录，自动把聊天、文档、任务、日历、代码提交汇总到一起；也支持随手速记、直接粘贴群聊记录补录。
- **周报 / 月报 / 季报 / 年终总结一键切换**：时间范围随便拉，跨月、跨季度照样能回溯；上个周期没闭环的事项会自动带到本期，不容易遗漏。
- **每条内容都有出处，不瞎编**：先基于真实记录做归类统计，点开任意一条结论都能回看对应的原始记录；大模型只是可选项（用于帮着过滤差旅/闲聊噪音、润色表达和问答），**不配 API Key 也能完整使用**。
- **改报告像聊天一样简单**：觉得某段太啰嗦、想把重点项目置顶、或者临时补一条进展，在底部输入框直接说就行，改完不满意支持一键撤销，确认后可导出独立 HTML 文件直接分享。
- **数据只存在你本地，开箱即用**：全部记录保存在本地 SQLite，纯 Python 标准库实现，**不用 `pip install` 任何第三方依赖**，也不上传你的工作隐私。

---

## 支持接入哪些来源？

- **日常办公协同**：飞书（`lark-cli`）、钉钉（`dws`）、企业微信（`wecom-cli`）、POPO（`popo-cli`）、Google Workspace（`gws`）、Microsoft 365（`m365`）、通用邮箱（`himalaya`）
- **研发与项目管理**：本地 Git 仓库、GitHub（`gh`）、GitLab（`glab`）、Jira / Confluence（`acli`）、Linear（`linear`）
- **个人知识与日常轨迹**：Notion（`ntn`）、Todoist（`td`）、本地工作文件夹（按修改时间增量扫描）、Chrome / Edge 浏览记录（按主题筛选）、微信合规导出记录、AI 编程工具会话日志、文字速记

> 没装某个 CLI 或某个平台登录过期了，界面会直接提示你，不会悄悄漏数据。

---

## 快速开始

只要电脑上有 **Python 3.8+** 就能直接跑，不需要安装任何第三方依赖。

### 1. 下载代码

```bash
git clone https://github.com/ShadowsenceAGI/BriefDesk.git
cd BriefDesk
```

### 2. 配置环境变量（可选）

不配置也能直接启动体验。如果想接入大模型帮忙做降噪总结和问答，复制一份配置模板填入 API Key 即可：

```bash
cp .env.example .env
# 在 .env 中填入你的 API Key（也可以启动后直接在网页设置里填写）
```

### 3. 启动

```bash
./start.sh
# 指定端口：
./start.sh 8234
# 或直接用 Python 运行：
python3 backend/server.py
```

启动后浏览器打开：`http://127.0.0.1:8234`

---

## 环境变量说明

所有配置均通过环境变量或根目录 `.env` 读取（`.env` 已在 `.gitignore` 中忽略，不会被提交）：

| 变量名 | 默认值 | 说明 |
|---|---|---|
| `BRIEFDESK_HOST` | `127.0.0.1` | 本地服务监听地址 |
| `BRIEFDESK_PORT` | `8234` | 本地服务端口 |
| `BRIEFDESK_DATA_DIR` | `./data` | 本地数据目录 |
| `BRIEFDESK_DB_PATH` | `./data/report_v2.db` | SQLite 数据库路径 |
| `BRIEF_DESK_LLM_PROVIDER` | `deepseek` | 大模型服务商（`deepseek` / `openai` / `qwen` / `doubao` / `ollama` / `custom`） |
| `BRIEF_DESK_LLM_API_KEY` | *(空)* | 大模型 API Key（也兼容 `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` / `LLM_API_KEY`） |
| `BRIEF_DESK_LLM_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI 兼容接口地址 |
| `BRIEF_DESK_LLM_MODEL` | `deepseek-chat` | 模型名称 |
| `BRIEFDESK_PROJECT_ALIASES_JSON` | *(空)* | 可选：自定义项目别名映射 JSON，如 `{"项目A":["关键词1","关键词2"]}` |
| `BRIEFDESK_NOISE_GROUP_KEYWORDS` | *(空)* | 可选：逗号分隔的非工作群过滤关键词 |

---

## 目录一览

```text
BriefDesk/
├── backend/       # 本地 HTTP 服务、SQLite 存储与演示数据
├── connectors/    # 各平台 CLI / MCP / 本地目录与速记采集器
├── pipeline/      # 原始记录整理、实体关系与跨源任务提取
├── engine/        # 报告汇总、规则校验、局部改写、LLM 客户端与 HTML 导出
├── web/           # 原生前端界面（无需编译打包）
├── tests/         # 端到端测试
├── docs/          # 架构设计说明（docs/ARCHITECTURE.md）
├── .env.example   # 环境变量模板
└── start.sh       # 一键启动脚本
```

---

## 运行测试

```bash
python3 tests/test_e2e.py
```

看到 `ALL_E2E_ASSERTIONS_PASSED` 即表示核心流程全部通过。

---

## 更多文档与开源协议

- 详细技术架构见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- 本项目采用 [MIT License](LICENSE) 开源
