"""Zero-code Declarative CLI Driver: turn any JSON-emitting open-source CLI recipe into a BaseConnector."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import (
    classify_cli_error,
    extract_json_path,
    find_binary,
    normalize_timestamp,
    run_cli_json,
)


class DeclarativeCLIConnector(BaseConnector):
    """Drives any open-source CLI described by a JSON recipe file (zero Python boilerplate)."""

    def __init__(self, recipe: Dict[str, Any]) -> None:
        self.recipe = recipe
        self.manifest = ConnectorManifest(
            id=recipe["id"],
            name=recipe["name"],
            platform=recipe.get("platform", recipe["name"]),
            category=recipe.get("category", "code_pm"),
            driver="declarative_cli",
            tier=int(recipe.get("tier", 1)),
            binary=recipe["binary"],
            capabilities=list(recipe.get("capabilities", [])),
            repo_url=recipe.get("repo_url", ""),
            install_hint=recipe.get("install_hint", ""),
            auth_hint=recipe.get("auth_hint", ""),
            default_enabled=bool(recipe.get("default_enabled", True)),
        )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        bin_path = find_binary(self.manifest.binary or "")
        if not bin_path:
            return ProbeResult(
                installed=False,
                status="not_installed",
                detail=f"未检测到 {self.manifest.binary}；安装参考：{self.manifest.install_hint}",
            )
        auth_cmd = self.recipe.get("auth_check_args")
        if auth_cmd:
            ok, _, err = run_cli_json(bin_path, auth_cmd, timeout=8)
            if not ok:
                st = classify_cli_error(err)
                return ProbeResult(
                    installed=True,
                    status=st,
                    binary_path=bin_path,
                    detail=f"{self.manifest.binary} 已安装但未就绪：{err[:120]}（{self.manifest.auth_hint}）",
                )
        return ProbeResult(
            installed=True,
            status="ok",
            binary_path=bin_path,
            detail=f"已检测到 {bin_path}，可按配方执行采集",
        )

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        bin_path = find_binary(self.manifest.binary or "")
        if not bin_path:
            return PullResult(
                ok=False,
                status="not_installed",
                detail=f"未检测到 {self.manifest.binary}，请先安装：{self.manifest.install_hint}",
            )

        records: List[RawRecord] = []
        warnings: List[str] = []
        counts: Dict[str, int] = {}
        new_cursors: Dict[str, str] = {}
        fmt_vars = {
            "start_date": window.start_date[:10],
            "end_date": window.end_date[:10],
            "start_ms": str(window.start_ms),
            "end_ms": str(window.end_ms),
        }

        for stream in self.recipe.get("streams", []):
            sname = stream["name"]
            kind = stream.get("record_kind", "task")
            args = [str(a).format(**fmt_vars) for a in stream.get("args", [])]
            ok, payload, err = run_cli_json(bin_path, args, timeout=int(stream.get("timeout", 15)))
            if not ok:
                st = classify_cli_error(err)
                if st == "auth_required":
                    return PullResult(
                        ok=False,
                        status="auth_required",
                        detail=f"{self.manifest.name} 未登录或认证失效：{err[:120]}（请执行 {self.manifest.auth_hint}）",
                    )
                warnings.append(f"{sname}: {err[:90]}")
                continue

            items = extract_json_path(payload, stream.get("items_path", "")) if stream.get("items_path") else payload
            if not isinstance(items, list):
                items = [items] if isinstance(items, dict) and "_raw" not in items else []

            fmap = stream.get("field_map", {})
            added_stream = 0
            for idx, it in enumerate(items):
                if not isinstance(it, dict):
                    continue
                ext_id = str(extract_json_path(it, fmap.get("external_id", "id")) or f"{sname}_{idx}")
                occ = normalize_timestamp(extract_json_path(it, fmap.get("occurred_at", "updated_at")))
                if not (window.start_ts <= occ <= window.end_ts):
                    # Keep open tasks even if created earlier
                    if kind != "task":
                        continue
                title = str(extract_json_path(it, fmap.get("title", "title")) or "").strip()
                body = str(extract_json_path(it, fmap.get("body", "description")) or title).strip()
                actor = str(extract_json_path(it, fmap.get("actor_name", "author")) or "我").strip()
                container = str(extract_json_path(it, fmap.get("container_name", "project")) or self.manifest.platform).strip()
                url = str(extract_json_path(it, fmap.get("url", "url")) or "").strip()
                status_val = str(extract_json_path(it, fmap.get("status", "status")) or "open").strip().lower()
                due_val = str(extract_json_path(it, fmap.get("due_at", "due_date")) or "").strip()

                records.append(
                    RawRecord(
                        source=self.manifest.id,
                        record_kind=kind,
                        external_id=ext_id,
                        occurred_at=occ,
                        actor_name=actor or "我",
                        container_name=container or self.manifest.platform,
                        title=title[:180],
                        body=body[:600],
                        url=url,
                        structured_fields={"status": status_val, "due_at": due_val, "stream": sname},
                        raw_payload=it,
                    )
                )
                added_stream += 1
            counts[sname] = added_stream
            new_cursors[sname] = window.end_ts

        status = "partial" if warnings else "ok"
        detail = f"{self.manifest.name} 采集完成：共获取 {len(records)} 条原始记录" + (
            f"；提示：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors=new_cursors,
            warnings=warnings,
            detail=detail,
            counts=counts,
        )


def load_declarative_recipes(recipes_dir: Path) -> List[DeclarativeCLIConnector]:
    connectors: List[DeclarativeCLIConnector] = []
    if not recipes_dir.exists():
        return connectors
    for fp in sorted(recipes_dir.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("id") and data.get("binary"):
                connectors.append(DeclarativeCLIConnector(data))
        except Exception:
            continue
    return connectors
