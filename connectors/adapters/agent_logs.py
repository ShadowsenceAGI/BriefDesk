"""AI Coding Agent local session logs collector (Claude Code / Codex)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow


DEFAULT_AGENT_LOG_DIRS = [
    ("claude_code", Path("~/.claude/projects").expanduser()),
    ("codex", Path("~/.codex/sessions").expanduser()),
]


class AgentLogsConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="agent_logs",
        name="AI Coding Agent 会话轨迹",
        platform="Claude Code / Codex 本地日志",
        category="local_agent",
        driver="local",
        tier=1,
        binary=None,
        capabilities=["code_change", "deliverable", "fact"],
        repo_url="",
        install_hint="自动读取本地 ~/.claude/projects 与 ~/.codex/sessions",
        auth_hint="本地只读，免登录",
        default_enabled=False,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        found = [name for name, p in DEFAULT_AGENT_LOG_DIRS if p.exists()]
        if not found:
            return ProbeResult(installed=False, status="ready", detail="未检测到本地 Claude Code / Codex 会话目录")
        return ProbeResult(
            installed=True,
            status="ok",
            detail=f"检测到本地 Agent 会话目录：{', '.join(found)}",
        )

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        records: List[RawRecord] = []
        scanned = 0
        for agent_name, base_dir in DEFAULT_AGENT_LOG_DIRS:
            if not base_dir.exists():
                continue
            for fp in sorted(base_dir.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:40]:
                try:
                    mtime_str = datetime.fromtimestamp(fp.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    if not (window.start_ts <= mtime_str <= window.end_ts):
                        continue
                    scanned += 1
                    first_user_prompt = ""
                    with fp.open("r", encoding="utf-8", errors="ignore") as f:
                        for _ in range(30):
                            line = f.readline()
                            if not line:
                                break
                            try:
                                obj = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            role = obj.get("type") or obj.get("role") or ""
                            msg = obj.get("message") or obj
                            content = msg.get("content") if isinstance(msg, dict) else ""
                            if isinstance(content, list):
                                texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
                                content = " ".join(texts)
                            if role in ("user", "human") and isinstance(content, str) and len(content.strip()) >= 8:
                                first_user_prompt = content.strip().replace("\n", " ")[:180]
                                break
                    if not first_user_prompt:
                        continue
                    proj_name = fp.parent.name.lstrip("-").split("-")[-1] or f"{agent_name} 工作流"
                    records.append(
                        RawRecord(
                            source=self.manifest.id,
                            record_kind="code_change",
                            external_id=f"{agent_name}:{fp.stem}",
                            occurred_at=mtime_str,
                            actor_name="我",
                            container_name=proj_name[:24],
                            title=f"[{agent_name}] {first_user_prompt[:80]}",
                            body=first_user_prompt,
                            structured_fields={"agent": agent_name, "session_file": str(fp)},
                            raw_payload={"agent": agent_name, "file": str(fp), "prompt": first_user_prompt},
                        )
                    )
                except Exception:
                    continue

        return PullResult(
            ok=True,
            status="ok",
            records=records,
            new_cursors={"agent_logs": window.end_ts},
            detail=f"AI Agent 会话轨迹采集完成：扫描 {scanned} 个会话，提取 {len(records)} 条工作记录",
            counts={"sessions": len(records)},
        )
