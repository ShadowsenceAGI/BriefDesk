# BriefDesk

**本地优先、零外部依赖的多源智能工作汇报与跨周期记忆工作台**  
*A local-first, zero-dependency multi-source work reporting & mechanical-memory workspace.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20External%20Deps-brightgreen.svg)](#快速开始)

---

## 核心理念

1. **确定性优先（Deterministic First）**：数字、实体、时间窗口与主语归属全部由规则与 SQL 可复算产出；大模型（LLM）为可选项，仅负责语义降噪、叙事提炼与局部改写。
2. **三层证据可回链（3-Layer Traceability）**：汇报正文保持高信息密度、去修辞、无日期流水；每条结论均可展开三层证据（过程时间线 / 原始记录 / 数据记录）。
3. **失败显式可观测（Explicit Failures）**：任何采集源认证失效、CLI 未安装、权限受限或解析失败均显式记录与提示，绝不静默降级为 0。
4. **本地优先与合规边界（Local-First & Compliant）**：全部数据存储于本地 SQLite，仅通过官方开放 CLI / MCP 或用户主动授权的本地目录采集，不逆向、不上传隐私数据。

---

## 核心能力

- **开放 CLI / MCP 多源采集引擎**：内置统一连接器协议（`BaseConnector` + 声明式 JSON 配方 + MCP 桥接），开箱支持：
  - **协同办公**：飞书 `lark-cli`、钉钉 `dws`、企业微信 `wecom-cli`、POPO `popo-cli`、Google Workspace `gws`、Microsoft 365 `m365`、IMAP 邮箱 `himalaya`
  - **研发与项目**：本地多仓库 `git`、GitHub `gh`、GitLab `glab`、Jira/Confluence `acli`、Linear `linear`
  - **知识库与本地轨迹**：Notion `ntn`、Todoist `td`、本地知识库增量扫描（`mtime` 感知）、浏览器历史定向提取、微信合规导出解析、AI 编程代理会话日志、文字/语音速记自动回填
- **实体关系图谱与跨源任务账本**：自动对齐跨源实体与别名，构建实体关系边与统一任务状态机。
- **周 / 月 / 季 / 年四级多周期汇总**：支持任意时间窗口滑动回溯，自动追踪上期未闭环事项（Carryover）。
- **极简交互与局部精修**：主界面直达可编辑汇报视图 + Chat Bar 速记/问答 + 槽位澄清 + 段落级局部重生成（支持撤销）+ 零外链独立 HTML 导出。

---

## 项目结构

```text
BriefDesk/
├── backend/              # 零依赖 HTTP API 服务、SQLite 时间链路存储、脱敏演示数据
├── connectors/           # 多源开放 CLI / MCP / 本地增量采集器
│   ├── adapters/         # Tier 0 协同与研发 CLI 适配器（lark/dws/wecom/popo/gh/git 等）
│   ├── drivers/          # 通用子进程驱动、声明式 JSON CLI 驱动、MCP 桥接驱动
│   ├── recipes/          # 零代码 JSON 扩展配方（gws/m365/glab/acli/linear/notion 等）
│   ├── local_kb/         # 本地文件夹增量扫描（基于 mtime + SHA-256 去重）
│   ├── browser/          # Chrome / Edge 历史记录主题定向提取
│   ├── wechat_local/     # 微信合规导出记录与附件解析
│   └── quick_note/       # 文字速记 / 群聊粘贴结构化解析
├── pipeline/             # 原始记录归一化、实体图谱与跨源任务账本抽取
├── engine/               # 多周期汇总、质量门禁 Checker、反馈闭环、LLM 客户端、HTML 导出
├── web/                  # 原生 HTML/CSS/JS 前端工作台（无构建步骤）
├── tests/                # 端到端自动化验证测试
├── docs/                 # 架构设计文档（docs/ARCHITECTURE.md）
├── .env.example          # 环境变量配置模板
└── start.sh              # 一键启动脚本
```

---

## 快速开始

### 环境要求

- **Python 3.8+**（纯标准库实现，**无需安装任何第三方 pip 依赖**）

### 1. 克隆仓库

```bash
git clone https://github.com/ShadowsenceAGI/BriefDesk.git
cd BriefDesk
```

### 2. 配置环境变量（可选）

不配置任何 API Key 也可以直接以**纯规则模式**启动并体验完整功能。如需启用大模型语义降噪与问答增强，复制模板并填入密钥：

```bash
cp .env.example .env
# 编辑 .env，填入 BRIEF_DESK_LLM_API_KEY 等配置（或在启动后的 Web 界面中直接配置）
```

### 3. 启动服务

```bash
./start.sh
# 或指定端口：
./start.sh 8234
# 或直接通过 Python 启动：
python3 backend/server.py
```

启动后在浏览器访问：`http://127.0.0.1:8234`

---

## 环境变量说明

所有环境与密钥配置均通过环境变量或根目录 `.env` 文件读取（`.env` 已在 `.gitignore` 中排除）：

| 变量名 | 默认值 | 说明 |
|---|---|---|
| `BRIEFDESK_HOST` | `127.0.0.1` | 本地 HTTP 服务监听地址 |
| `BRIEFDESK_PORT` | `8234` | 本地 HTTP 服务端口 |
| `BRIEFDESK_DATA_DIR` | `./data` | 本地数据存储目录 |
| `BRIEFDESK_DB_PATH` | `./data/report_v2.db` | SQLite 数据库文件路径 |
| `BRIEF_DESK_LLM_PROVIDER` | `deepseek` | 大模型服务商（`deepseek` / `openai` / `qwen` / `doubao` / `ollama` / `custom`） |
| `BRIEF_DESK_LLM_API_KEY` | *(空)* | 大模型 API Key（也兼容 `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` / `LLM_API_KEY`） |
| `BRIEF_DESK_LLM_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI 兼容接口地址 |
| `BRIEF_DESK_LLM_MODEL` | `deepseek-chat` | 模型名称 |
| `BRIEFDESK_PROJECT_ALIASES_JSON` | *(空)* | 可选：自定义项目别名关键词映射 JSON，如 `{"项目A":["关键词1","关键词2"]}` |
| `BRIEFDESK_NOISE_GROUP_KEYWORDS` | *(空)* | 可选：逗号分隔的非工作群过滤关键词 |

---

## 运行测试

```bash
python3 tests/test_e2e.py
```

看到 `ALL_E2E_ASSERTIONS_PASSED` 即表示端到端核心链路（汇报汇总、4/4 质量门禁、速记去重、局部反馈与撤销、本地知识库增量扫描、CLI 生态探测、实体图谱、多周期汇总、独立 HTML 导出）全部通过。

---

## 架构文档

详细的六层解耦架构与多源连接器设计请参阅 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
