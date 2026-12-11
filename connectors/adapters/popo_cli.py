"""POPO CLI adapter wrapping the existing popo-cli probe into the unified BaseConnector protocol."""

from __future__ import annotations

from typing import Any, Dict, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, TimeWindow
from connectors.drivers.subprocess_cli import classify_cli_error, find_binary, run_cli_json


class PopoCLIConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="popo_cli",
        name="POPO CLI",
        platform="网易 POPO",
        category="im_suite",
        driver="cli",
        tier=0,
        binary="popo-cli",
        capabilities=["message", "doc", "task", "calendar"],
        repo_url="https://cli.popo.netease.com/#install",
        install_hint="https://cli.popo.netease.com/#install",
        auth_hint="popo-cli auth login",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        bin_path = find_binary("popo-cli")
        if not bin_path:
            return ProbeResult(
                installed=False,
                status="not_installed",
                detail="本机未检测到 popo-cli（安装：https://cli.popo.netease.com/#install）",
            )
        ok, payload, err = run_cli_json(bin_path, ["popo", "task_user_info"], timeout=8)
        if ok and isinstance(payload, dict) and payload.get("ok") is not False:
            return ProbeResult(installed=True, status="ok", binary_path=bin_path, detail="popo-cli 已登录可用")
        return ProbeResult(
            installed=True,
            status=classify_cli_error(err or str(payload)),
            binary_path=bin_path,
            detail=f"popo-cli 未登录或网络受限：{(err or str(payload))[:120]}",
        )

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        # Delegated through Orchestrator -> legacy collect_popo_live for full backward compatibility
        return PullResult(ok=True, status="delegated", detail="通过 POPO 专用采集器执行")
