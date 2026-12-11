"""Unified Connector Registry: discovers all first-class adapters + declarative JSON CLI recipes + MCP bridge."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.db import ensure_connector_config, log_run
from connectors.adapters.agent_logs import AgentLogsConnector
from connectors.adapters.dws_cli import DingTalkDWSConnector
from connectors.adapters.github_cli import GitHubCLIConnector
from connectors.adapters.lark_cli import LarkCLIConnector
from connectors.adapters.local_git import LocalGitConnector
from connectors.adapters.local_sources import (
    BrowserHistoryConnector,
    LocalKBConnector,
    QuickNoteConnector,
    WeChatLocalConnector,
    WindowContextConnector,
)
from connectors.adapters.popo_cli import PopoCLIConnector
from connectors.adapters.wecom_cli import WeComCLIConnector
from connectors.base import BaseConnector
from connectors.drivers.declarative_cli import load_declarative_recipes
from connectors.drivers.mcp_bridge import MCPBridgeConnector

RECIPES_DIR = Path(__file__).resolve().parent / "recipes"


def get_all_connectors() -> List[BaseConnector]:
    """Return all registered v3 connectors (Tier 0 first-class + declarative recipes + MCP bridge)."""
    first_class: List[BaseConnector] = [
        PopoCLIConnector(),
        LarkCLIConnector(),
        DingTalkDWSConnector(),
        WeComCLIConnector(),
        LocalGitConnector(),
        GitHubCLIConnector(),
        AgentLogsConnector(),
        LocalKBConnector(),
        BrowserHistoryConnector(),
        WeChatLocalConnector(),
        WindowContextConnector(),
        QuickNoteConnector(),
        MCPBridgeConnector(),
    ]
    recipes = load_declarative_recipes(RECIPES_DIR)
    seen = {c.manifest.id for c in first_class}
    for r in recipes:
        if r.manifest.id not in seen:
            first_class.append(r)
            seen.add(r.manifest.id)
    return first_class


def get_connector_by_id(connector_id: str) -> Optional[BaseConnector]:
    for c in get_all_connectors():
        if c.manifest.id == connector_id:
            return c
    return None


def probe_all_connectors(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Probe every registered CLI/local/MCP connector and persist status into connector_configs."""
    connectors = get_all_connectors()
    catalog: List[Dict[str, Any]] = []
    installed_ids: List[str] = []

    for c in connectors:
        m = c.manifest
        ensure_connector_config(
            conn,
            connector_id=m.id,
            kind=m.driver,
            name=m.name,
            enabled=1 if m.default_enabled else 0,
            config={"binary": m.binary, "category": m.category, "tier": m.tier},
            status="ready",
            message=m.install_hint,
        )
        row = conn.execute("SELECT config_json FROM connector_configs WHERE id=?", (m.id,)).fetchone()
        import json
        cfg = json.loads(row["config_json"] or "{}") if row else {}
        pr = c.probe(cfg)
        if pr.installed:
            installed_ids.append(m.id)
        log_run(conn, m.id, pr.status, 0, 0, pr.detail)
        catalog.append(
            {
                **m.to_dict(),
                **pr.to_dict(),
            }
        )

    summary = f"已探测 {len(catalog)} 个开放采集源，本机已就绪 {len(installed_ids)} 个：{', '.join(installed_ids) or '无'}"
    log_run(conn, "ext_cli_mcp", "ok" if installed_ids else "ready", 0, 0, summary)
    conn.commit()
    return {
        "ok": True,
        "total": len(catalog),
        "installed": installed_ids,
        "connectors": catalog,
        "clis": catalog,  # backward-compatible alias
        "detail": summary,
    }
