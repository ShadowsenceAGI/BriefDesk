"""Backward-compatible facade delegating to the v3 unified Connector Registry."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict

from connectors.drivers.subprocess_cli import find_binary
from connectors.registry import probe_all_connectors


def probe_cli_ecosystem(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Probe the full open CLI / local / MCP ecosystem via v3 registry."""
    return probe_all_connectors(conn)
