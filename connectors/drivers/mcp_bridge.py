"""Generic MCP (Model Context Protocol) Bridge Driver for tools without standalone CLIs."""

from __future__ import annotations

from typing import Any, Dict, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, TimeWindow
from connectors.drivers.subprocess_cli import find_binary


class MCPBridgeConnector(BaseConnector):
    """Standardized bridge slot for stdio/HTTP MCP servers (e.g. Yuque, Tapd, Notion, Slack MCP)."""

    def __init__(self) -> None:
        self.manifest = ConnectorManifest(
            id="mcp_bridge",
            name="通用 MCP Server 桥接器",
            platform="MCP 生态（语雀 / Tapd / WPS / Slack / 自定义）",
            category="knowledge",
            driver="mcp",
            tier=1,
            binary="npx",
            capabilities=["doc", "task", "message", "custom_mcp"],
            repo_url="https://modelcontextprotocol.io",
            install_hint="在数据源配置中填入 stdio MCP Server 命令与工具映射",
            auth_hint="按各 MCP Server 环境变量配置 Token",
            default_enabled=False,
        )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        servers = (config or {}).get("servers", [])
        npx_path = find_binary("npx")
        if not servers:
            return ProbeResult(
                installed=bool(npx_path),
                status="ready",
                binary_path=npx_path,
                detail="MCP 桥接器已就绪；配置任意 stdio/HTTP MCP Server 即可接入无官方 CLI 的工具（如语雀/Tapd/WPS）",
            )
        return ProbeResult(
            installed=bool(npx_path),
            status="ok",
            binary_path=npx_path,
            detail=f"已配置 {len(servers)} 个 MCP Server",
        )

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        servers = (config or {}).get("servers", [])
        if not servers:
            return PullResult(
                ok=True,
                status="unconfigured",
                detail="尚未配置 MCP Server（可在数据源中添加语雀/Tapd/Slack 等 MCP 节点）",
            )
        return PullResult(
            ok=True,
            status="ready",
            detail=f"已识别 {len(servers)} 个 MCP 配置节点，等待触发对应工具拉取",
        )
