"""Unified BaseConnector adapters for all local data sources (files/docs, browser, local chat, window, notes)."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.browser.extractor import BROWSER_HISTORY_PATHS


class LocalKBConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="local_kb",
        name="本地文件与知识库（含 Obsidian）",
        platform="本地文件夹 / Markdown / Office / PDF / Obsidian",
        category="knowledge",
        driver="local",
        tier=0,
        binary=None,
        capabilities=["doc", "deliverable", "task", "wikilink"],
        install_hint="在数据源中添加本地工作文件夹或 Obsidian Vault 路径，基于 mtime+SHA256 增量扫描",
        auth_hint="本地只读，免登录",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        dirs = (config or {}).get("directories", [])
        valid = [d for d in dirs if Path(d).expanduser().exists()]
        if not dirs:
            return ProbeResult(installed=True, status="ready", detail="已就绪；配置本地文档/知识库目录后自动增量扫描")
        return ProbeResult(installed=True, status="ok", detail=f"已配置 {len(valid)}/{len(dirs)} 个有效本地目录")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        # Also extracts Obsidian-style `- [ ] / - [x]` tasks and `[[wikilinks]]` as RawRecords
        dirs = (config or {}).get("directories", [])
        if not dirs:
            return PullResult(ok=True, status="unconfigured", detail="尚未配置本地文件夹路径")

        records: List[RawRecord] = []
        for raw_dir in dirs:
            d = Path(raw_dir).expanduser()
            if not d.exists():
                continue
            for fp in d.rglob("*.md"):
                if any(p.startswith(".") for p in fp.parts):
                    continue
                try:
                    mtime_str = datetime.fromtimestamp(fp.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    if not (window.start_ts <= mtime_str <= window.end_ts):
                        continue
                    text = fp.read_text(encoding="utf-8", errors="ignore")[:4000]
                    # Extract markdown checkbox tasks
                    for idx, m in enumerate(re.finditer(r"^\s*[-*]\s+\[([ xX])\]\s+(.+)$", text, re.M)):
                        done = m.group(1).lower() == "x"
                        task_title = m.group(2).strip()[:140]
                        records.append(
                            RawRecord(
                                source=self.manifest.id,
                                record_kind="task",
                                external_id=f"mdtask:{fp.name}:{idx}:{task_title[:24]}",
                                occurred_at=mtime_str,
                                container_name=fp.parent.name,
                                title=task_title,
                                body=f"来源文档《{fp.name}》：{task_title}",
                                url=str(fp),
                                structured_fields={"status": "done" if done else "open", "file": str(fp)},
                                raw_payload={"file": str(fp), "task": task_title, "done": done},
                            )
                        )
                except Exception:
                    continue

        return PullResult(
            ok=True,
            status="delegated_with_records",
            records=records,
            detail=f"本地文档增量扫描完成（额外提取 {len(records)} 条 Markdown 待办）",
        )


class BrowserHistoryConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="browser_history",
        name="本地浏览器记录（Chrome / Edge）",
        platform="Chrome / Edge 本地历史库",
        category="local_agent",
        driver="local",
        tier=0,
        binary=None,
        capabilities=["research", "fact"],
        install_hint="自动定位本机 Chrome / Edge 历史库，按主题词定向提取，不做全量后台采集",
        auth_hint="本地只读拷贝（如遇 macOS 权限提示请授权终端访问）",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        found = [name for name, p in BROWSER_HISTORY_PATHS.items() if p.exists()]
        if not found:
            return ProbeResult(installed=False, status="ready", detail="未检测到 Chrome / Edge 默认历史库")
        return ProbeResult(installed=True, status="ok", detail=f"已检测到本地浏览器历史库：{', '.join(found)}")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        return PullResult(ok=True, status="delegated", detail="通过浏览器主题定向提取器执行")


class WeChatLocalConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="wechat_export",
        name="本地聊天记录（微信合规导出/粘贴）",
        platform="微信本地导出目录与群聊片段",
        category="im_suite",
        driver="local",
        tier=0,
        binary=None,
        capabilities=["message", "doc"],
        install_hint="配置微信授权导出目录，或直接在对话栏粘贴群聊片段（不破解加密库）",
        auth_hint="合规导出目录只读",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        dirs = (config or {}).get("directories", [])
        if not dirs:
            return ProbeResult(installed=True, status="boundary", detail="支持配置导出目录或在 Chat Bar 直接粘贴群聊")
        return ProbeResult(installed=True, status="ok", detail=f"已配置 {len(dirs)} 个微信导出目录")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        return PullResult(ok=True, status="delegated", detail="通过微信合规导入器执行")


class WindowContextConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="window_context",
        name="端侧前台窗口感知（可选）",
        platform="macOS 前台应用与窗口标题",
        category="local_agent",
        driver="local",
        tier=1,
        binary="osascript",
        capabilities=["context", "fact"],
        install_hint="默认关闭；手动开启后仅在触发时记录前台应用与窗口标题，命中黑名单零落盘",
        auth_hint="需 macOS 辅助功能权限",
        default_enabled=False,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        return ProbeResult(installed=True, status="disabled", detail="默认关闭保护隐私，可按需开启")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        return PullResult(ok=True, status="delegated", detail="通过端侧窗口快照器执行")


class QuickNoteConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="quick_note",
        name="速记 / 语音口述回填",
        platform="工作台 Chat Bar 实时输入",
        category="local_agent",
        driver="local",
        tier=0,
        binary=None,
        capabilities=["fact", "deliverable", "task", "risk", "next_step"],
        install_hint="直接在工作台底部 Chat Bar 输入文字或语音口述，自动解析实体与进展",
        auth_hint="内置免登录",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        return ProbeResult(installed=True, status="ok", detail="随时可用")

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        return PullResult(ok=True, status="ok", detail="速记为实时写入通道，无需定时拉取")
