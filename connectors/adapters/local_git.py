"""Local Git multi-repository commit collector (zero-auth, deterministic delivery evidence)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorManifest, ProbeResult, PullResult, RawRecord, TimeWindow
from connectors.drivers.subprocess_cli import find_binary


class LocalGitConnector(BaseConnector):
    manifest = ConnectorManifest(
        id="local_git",
        name="本地 Git 仓库提交",
        platform="Git（本地多仓库）",
        category="code_pm",
        driver="local",
        tier=0,
        binary="git",
        capabilities=["code_change", "deliverable"],
        repo_url="https://git-scm.com",
        install_hint="系统自带 git",
        auth_hint="免登录，配置本地仓库目录即可",
        default_enabled=True,
    )

    def probe(self, config: Optional[Dict[str, Any]] = None) -> ProbeResult:
        git_bin = find_binary("git")
        if not git_bin:
            return ProbeResult(installed=False, status="not_installed", detail="未检测到 git")
        repos = (config or {}).get("repos", [])
        return ProbeResult(
            installed=True,
            status="ok" if repos else "ready",
            binary_path=git_bin,
            detail=f"已就绪（当前配置 {len(repos)} 个本地仓库）" if repos else "git 已就绪；可配置工作区目录自动采集本人提交记录",
        )

    def pull(
        self,
        window: TimeWindow,
        cursors: Dict[str, str],
        config: Optional[Dict[str, Any]] = None,
    ) -> PullResult:
        git_bin = find_binary("git")
        if not git_bin:
            return PullResult(ok=False, status="not_installed", detail="未检测到 git")

        repos: List[str] = list((config or {}).get("repos", []))
        if not repos:
            return PullResult(
                ok=True,
                status="unconfigured",
                detail="尚未配置本地 Git 仓库路径（可在数据源中添加项目目录）",
            )

        author_filter = ((config or {}).get("author") or "").strip()
        records: List[RawRecord] = []
        warnings: List[str] = []
        new_cursors: Dict[str, str] = {}

        for raw_repo in repos:
            rpath = Path(raw_repo).expanduser().resolve()
            if not (rpath / ".git").exists():
                warnings.append(f"非 Git 仓库：{raw_repo}")
                continue

            repo_name = rpath.name
            author = author_filter
            if not author:
                p_auth = subprocess.run(
                    [git_bin, "-C", str(rpath), "config", "user.name"],
                    capture_output=True, text=True, timeout=5,
                )
                author = (p_auth.stdout or "").strip()

            cmd = [
                git_bin, "-C", str(rpath), "log",
                f"--since={window.start_ts}",
                f"--until={window.end_ts}",
                "--date=format:%Y-%m-%d %H:%M:%S",
                "--pretty=format:%H%x1f%ad%x1f%an%x1f%ae%x1f%s",
                "--max-count=100",
            ]
            if author:
                cmd.append(f"--author={author}")

            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if proc.returncode != 0:
                    warnings.append(f"{repo_name}: {(proc.stderr or 'git log 失败')[:80]}")
                    continue
                for line in (proc.stdout or "").splitlines():
                    parts = line.split("\x1f")
                    if len(parts) < 5:
                        continue
                    sha, dt_str, aname, aemail, subj = parts[:5]
                    if subj.startswith("Merge "):
                        continue
                    records.append(
                        RawRecord(
                            source=self.manifest.id,
                            record_kind="code_change",
                            external_id=f"{repo_name}:{sha[:12]}",
                            occurred_at=dt_str,
                            actor_name=aname or "我",
                            actor_external_id=aemail,
                            actor_role="owner",
                            container_name=repo_name,
                            title=subj[:160],
                            body=f"[{repo_name}] {subj}",
                            structured_fields={"commit": sha, "repo_path": str(rpath), "email": aemail},
                            raw_payload={"sha": sha, "repo": repo_name, "author": aname, "email": aemail, "subject": subj},
                        )
                    )
                new_cursors[f"git:{rpath}"] = window.end_ts
            except Exception as exc:
                warnings.append(f"{repo_name}: {str(exc)[:80]}")

        status = "partial" if warnings else "ok"
        detail = f"本地 Git 采集完成：扫描 {len(repos)} 个仓库，获取 {len(records)} 条提交" + (
            f"；告警：{'；'.join(warnings[:2])}" if warnings else ""
        )
        return PullResult(
            ok=True,
            status=status,
            records=records,
            new_cursors=new_cursors,
            warnings=warnings,
            detail=detail,
            counts={"commits": len(records)},
        )
