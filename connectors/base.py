"""Unified Connector Protocol & Data Contracts for AI Work Report v3."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class TimeWindow:
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD

    @property
    def start_ts(self) -> str:
        return f"{self.start_date[:10]} 00:00:00"

    @property
    def end_ts(self) -> str:
        return f"{self.end_date[:10]} 23:59:59"

    @property
    def start_ms(self) -> int:
        return int(datetime.strptime(self.start_ts, "%Y-%m-%d %H:%M:%S").timestamp() * 1000)

    @property
    def end_ms(self) -> int:
        return int(datetime.strptime(self.end_ts, "%Y-%m-%d %H:%M:%S").timestamp() * 1000)


@dataclass
class ConnectorManifest:
    id: str
    name: str
    platform: str
    category: str  # im_suite | code_pm | knowledge | mail_cal | local_agent | crm
    driver: str    # cli | declarative_cli | mcp | local
    tier: int = 1  # 0=core, 1=high-roi, 2=extended
    binary: Optional[str] = None
    capabilities: List[str] = field(default_factory=list)
    repo_url: str = ""
    install_hint: str = ""
    auth_hint: str = ""
    default_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "platform": self.platform,
            "category": self.category,
            "driver": self.driver,
            "tier": self.tier,
            "binary": self.binary,
            "capabilities": list(self.capabilities),
            "repo_url": self.repo_url,
            "install_hint": self.install_hint,
            "auth_hint": self.auth_hint,
            "default_enabled": self.default_enabled,
        }


@dataclass
class ProbeResult:
    installed: bool
    status: str  # ok | installed | not_installed | auth_required | permission_denied | ready | disabled | error
    binary_path: str = ""
    version: str = ""
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "installed": self.installed,
            "status": self.status,
            "path": self.binary_path,
            "version": self.version,
            "detail": self.detail,
        }


@dataclass
class RawRecord:
    source: str
    record_kind: str  # message | doc | task | meeting | code_change | email | deal
    external_id: str
    occurred_at: str
    actor_name: str = "我"
    actor_external_id: str = ""
    actor_role: str = "owner"  # owner | contributor | reviewer | mentioned
    container_name: str = ""
    title: str = ""
    body: str = ""
    url: str = ""
    structured_fields: Dict[str, Any] = field(default_factory=dict)
    raw_payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PullResult:
    ok: bool
    status: str  # ok | partial | not_installed | auth_required | permission_denied | network_blocked | unconfigured | error
    records: List[RawRecord] = field(default_factory=list)
    new_cursors: Dict[str, str] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    detail: str = ""
    counts: Dict[str, int] = field(default_factory=dict)


class BaseConnector(ABC):
    manifest: ConnectorManifest

    @abstractmethod
    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        """Check binary/resource availability and explicit auth/permission status."""

    @abstractmethod
    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        """Fetch raw records within window using optional incremental cursors."""
