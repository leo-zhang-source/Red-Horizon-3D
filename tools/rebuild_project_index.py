#!/usr/bin/env python3
"""Rebuild the human and machine-readable project indexes."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
OUTPUTS = PROJECT / "outputs"
DOCS = PROJECT / "docs"
REGISTRY_PATH = DOCS / "run_registry.json"
RUN_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{4}_.+_v\d+$")
IGNORE_NAMES = {".DS_Store", "__pycache__"}


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    raise AssertionError("unreachable")


def visible_files(run_dir: Path) -> list[Path]:
    result = []
    for path in run_dir.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORE_NAMES for part in path.parts) or path.suffix == ".pyc":
            continue
        result.append(path)
    return sorted(result)


def md_link(label: str, target: Path) -> str:
    rel = target.relative_to(PROJECT)
    return f"[{label}](../{rel.as_posix()})"


def main() -> None:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    metadata = registry["runs"]
    all_run_dirs = sorted(path for path in OUTPUTS.rglob("*") if path.is_dir() and RUN_PATTERN.fullmatch(path.name))
    all_run_paths = {path.resolve() for path in all_run_dirs}
    # Backups and engine snapshots can contain a copied run directory. They are
    # files inside the owning run, not another registry-level run.
    run_dirs = [
        path for path in all_run_dirs
        if not any(parent.resolve() in all_run_paths for parent in path.parents if parent != OUTPUTS)
    ]
    by_id: dict[str, list[Path]] = {}
    for path in run_dirs:
        by_id.setdefault(path.name, []).append(path)
    ambiguous = {run_id: paths for run_id, paths in by_id.items() if len(paths) > 1}
    if ambiguous:
        raise SystemExit(f"Ambiguous top-level run IDs: {ambiguous}")
    discovered = {path.name for path in run_dirs}
    missing = sorted(discovered - set(metadata))
    stale = sorted(set(metadata) - discovered)
    if missing or stale:
        raise SystemExit(f"Registry mismatch. missing={missing}, stale={stale}")

    runs = []
    for run_dir in run_dirs:
        info = metadata[run_dir.name]
        files = visible_files(run_dir)
        primary = []
        for rel in info.get("primary_outputs", []):
            target = run_dir / rel
            primary.append({"path": rel, "exists": target.is_file() or target.is_dir()})
        runs.append({
            "run_id": run_dir.name,
            "path": run_dir.relative_to(PROJECT).as_posix(),
            "stream": run_dir.parent.relative_to(OUTPUTS).as_posix(),
            "title": info["title"],
            "status": info["status"],
            "version": info["version"],
            "source_runs": info.get("source_runs", []),
            "tags": info.get("tags", []),
            "primary_outputs": primary,
            "file_count": len(files),
            "size_bytes": sum(path.stat().st_size for path in files),
            "models": [str(path.relative_to(run_dir)) for path in files if "models" in path.parts],
            "exports": [str(path.relative_to(run_dir)) for path in files if "exports" in path.parts],
            "reports": [str(path.relative_to(run_dir)) for path in files if "reports" in path.parts],
            "render_count": sum("renders" in path.parts for path in files),
        })

    catalog = {
        "schema_version": 1,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "current": registry["current"],
        "run_count": len(runs),
        "runs": sorted(runs, key=lambda item: item["run_id"]),
    }
    (DOCS / "project_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    grouped: dict[str, list[dict]] = {}
    for run in catalog["runs"]:
        grouped.setdefault(run["stream"], []).append(run)
    lines = [
        "# Red Horizon 3D 项目索引", "",
        f"共 {len(runs)} 个已登记批次。本文件由 `tools/rebuild_project_index.py` 生成，请修改 `run_registry.json` 后重建，不要直接手改。", "",
        "## 当前入口", "",
        f"- 主场景：`{registry['current']['world']}`",
        f"- 机械臂：`{registry['current']['robot_arm']}`",
        f"- 机械臂 Godot 集成：`{registry['current']['robot_integration']}`",
        f"- 动画指南：`{registry['current']['animation_guide']}`",
        f"- Godot 工程：`{registry['current']['godot_project']}/`", "",
    ]
    for stream in sorted(grouped):
        lines.extend([f"## `{stream}`", "", "| 批次 | 版本 | 状态 | 内容 | 主产物 | 规模 |", "|---|---|---|---|---|---|"])
        for run in sorted(grouped[stream], key=lambda item: item["run_id"]):
            run_dir = PROJECT / run["path"]
            links = []
            for item in run["primary_outputs"]:
                target = run_dir / item["path"]
                links.append(md_link(Path(item["path"]).name, target) if item["exists"] else f"MISSING: `{item['path']}`")
            lines.append(f"| `{run['run_id']}` | {run['version']} | {run['status']} | {run['title']} | {'<br>'.join(links)} | {run['file_count']} files / {human_size(run['size_bytes'])} |")
        lines.append("")
    (DOCS / "PROJECT_INDEX.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
