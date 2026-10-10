#!/usr/bin/env python3
"""Conservative, reversible cleanup for Red Horizon 3D.

Nothing is permanently deleted. Eligible files first move into a project-local
quarantine. Expired quarantine batches may later be moved to the macOS Trash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "AGENTS.md").exists())
POLICY_PATH = ROOT / "config" / "cleanup_policy.json"
REGISTRY_PATH = ROOT / "docs" / "run_registry.json"
RUN_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{4}_.+_v\d+$")
BATCH_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")


@dataclass(frozen=True)
class Candidate:
    path: str
    rule: str
    kind: str
    age_days: float
    size_bytes: int


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    raise AssertionError("unreachable")


def tree_stats(path: Path) -> tuple[int, float]:
    if path.is_symlink():
        return 0, path.lstat().st_mtime
    if path.is_file():
        stat = path.stat()
        return stat.st_size, stat.st_mtime
    total = 0
    latest = path.stat().st_mtime
    for base, dirs, files in os.walk(path, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(base) / name).is_symlink()]
        for name in files:
            item = Path(base) / name
            if item.is_symlink():
                continue
            try:
                stat = item.stat()
            except FileNotFoundError:
                continue
            total += stat.st_size
            latest = max(latest, stat.st_mtime)
    return total, latest


def path_digest(path: Path) -> str:
    digest = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    for item in sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink()):
        digest.update(item.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\0")
        with item.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


class CleanupProject:
    def __init__(self, root: Path = ROOT, policy_path: Path = POLICY_PATH) -> None:
        self.root = root.resolve()
        self.policy_path = policy_path.resolve()
        self.policy = load_json(self.policy_path)
        self.registry = load_json(self.root / "docs" / "run_registry.json")
        self.now = datetime.now().astimezone()
        self.now_timestamp = self.now.timestamp()
        self.quarantine = (self.root / self.policy["quarantine_dir"]).resolve()
        self.scan_roots = [(self.root / rel).resolve() for rel in self.policy["scan_roots"]]
        self.run_dirs = self._discover_run_dirs()
        self.run_metadata = self.registry["runs"]
        self.current_targets = self._current_targets()
        self.primary_outputs = self._primary_outputs()

    def validate(self) -> None:
        if self.policy.get("schema_version") != 1:
            raise ValueError("cleanup_policy.json schema_version must be 1")
        if not self.scan_roots:
            raise ValueError("scan_roots must not be empty")
        for scan_root in self.scan_roots:
            if not is_relative_to(scan_root, self.root) or scan_root == self.root:
                raise ValueError(f"unsafe scan root: {scan_root}")
        if not is_relative_to(self.quarantine, self.root) or self.quarantine == self.root:
            raise ValueError(f"unsafe quarantine path: {self.quarantine}")
        if self.quarantine in self.scan_roots:
            raise ValueError("quarantine cannot be a scan root")
        retention = self.policy.get("quarantine_retention_days")
        if not isinstance(retention, int) or retention < 7:
            raise ValueError("quarantine_retention_days must be an integer >= 7")

    def _discover_run_dirs(self) -> dict[str, Path]:
        candidates: list[Path] = []
        for scan_root in self.scan_roots:
            if not scan_root.exists():
                continue
            for path in scan_root.rglob("*"):
                if path.is_dir() and RUN_PATTERN.fullmatch(path.name):
                    candidates.append(path.resolve())
        # Engine snapshots and backups may contain a directory whose name happens
        # to be another run ID. Only top-level (non-nested) runs are registry runs.
        run_paths = set(candidates)
        canonical = [
            path for path in candidates
            if not any(parent in run_paths for parent in path.parents)
        ]
        duplicates: dict[str, list[Path]] = {}
        for path in canonical:
            duplicates.setdefault(path.name, []).append(path)
        ambiguous = {run_id: paths for run_id, paths in duplicates.items() if len(paths) > 1}
        if ambiguous:
            detail = "; ".join(f"{run_id}: {paths}" for run_id, paths in sorted(ambiguous.items()))
            raise ValueError(f"ambiguous registered run directories: {detail}")
        found = {path.name: path for path in canonical}
        return found

    def _current_targets(self) -> set[Path]:
        protected: set[Path] = set()
        if self.policy["protected"].get("protect_current_targets", True):
            current_dir = self.root / "current"
            if current_dir.exists():
                for item in current_dir.iterdir():
                    try:
                        protected.add(item.resolve(strict=True))
                    except FileNotFoundError:
                        continue
            for value in self.registry.get("current", {}).values():
                if value in self.run_dirs:
                    protected.add(self.run_dirs[value])
                direct = self.root / value
                if direct.exists():
                    protected.add(direct.resolve())
        return protected

    def _primary_outputs(self) -> set[Path]:
        protected: set[Path] = set()
        if not self.policy["protected"].get("protect_registry_primary_outputs", True):
            return protected
        for run_id, metadata in self.run_metadata.items():
            run_dir = self.run_dirs.get(run_id)
            if not run_dir:
                continue
            for rel in metadata.get("primary_outputs", []):
                protected.add((run_dir / rel).resolve())
        return protected

    def _run_for(self, path: Path) -> tuple[str | None, dict | None, Path | None]:
        for parent in (path, *path.parents):
            if RUN_PATTERN.fullmatch(parent.name):
                return parent.name, self.run_metadata.get(parent.name), parent.resolve()
            if parent == self.root:
                break
        return None, None, None

    def _protected_by_current(self, path: Path) -> bool:
        return any(path == target or is_relative_to(path, target) for target in self.current_targets)

    def _contains_primary(self, path: Path) -> bool:
        return any(primary == path or is_relative_to(primary, path) for primary in self.primary_outputs)

    def _protected_by_policy(self, path: Path) -> bool:
        protected = self.policy["protected"]
        relative = path.relative_to(self.root)
        segments = set(protected.get("never_automatic_path_segments", []))
        if any(part in segments for part in relative.parts):
            return True
        relative_text = relative.as_posix()
        for protected_rel in protected.get("never_automatic_relative_paths", []):
            marker = protected_rel.strip("/")
            if relative_text == marker or f"/{marker}/" in f"/{relative_text}/":
                return True
        return False

    def _age_and_size(self, path: Path) -> tuple[float, int]:
        size, latest_mtime = tree_stats(path)
        return max(0.0, (self.now_timestamp - latest_mtime) / 86400.0), size

    def _candidate(self, path: Path, rule: str, minimum_age: float) -> Candidate | None:
        path = path.resolve()
        if not path.exists() or path.is_symlink() or path == self.root:
            return None
        if not is_relative_to(path, self.root) or is_relative_to(path, self.quarantine):
            return None
        age_days, size_bytes = self._age_and_size(path)
        if age_days < minimum_age:
            return None
        if rule != "metadata_junk":
            if self._protected_by_current(path) or self._contains_primary(path) or self._protected_by_policy(path):
                return None
        return Candidate(
            path=path.relative_to(self.root).as_posix(),
            rule=rule,
            kind="directory" if path.is_dir() else "file",
            age_days=round(age_days, 2),
            size_bytes=size_bytes,
        )

    @staticmethod
    def _remove_overlaps(candidates: Iterable[Candidate]) -> list[Candidate]:
        ordered = sorted(candidates, key=lambda item: (len(Path(item.path).parts), item.path))
        accepted: list[Candidate] = []
        accepted_dirs: list[Path] = []
        accepted_paths: set[Path] = set()
        for candidate in ordered:
            rel = Path(candidate.path)
            if rel in accepted_paths or any(is_relative_to(rel, parent) for parent in accepted_dirs):
                continue
            accepted.append(candidate)
            accepted_paths.add(rel)
            if candidate.kind == "directory":
                accepted_dirs.append(rel)
        return sorted(accepted, key=lambda item: item.path)

    def scan(self) -> list[Candidate]:
        self.validate()
        candidates: list[Candidate] = []
        rules = self.policy["automatic_rules"]

        junk = rules["metadata_junk"]
        if junk.get("enabled", True):
            names = set(junk.get("file_names", []))
            suffixes = set(junk.get("file_suffixes", []))
            dir_names = set(junk.get("directory_names", []))
            minimum_age = float(junk.get("minimum_age_days", 0))
            for base, dirs, files in os.walk(self.root, followlinks=False):
                base_path = Path(base)
                dirs[:] = [
                    name for name in dirs
                    if name not in {".git", self.quarantine.name}
                    and not (base_path / name).is_symlink()
                ]
                for name in list(dirs):
                    if name in dir_names:
                        item = self._candidate(base_path / name, "metadata_junk", minimum_age)
                        if item:
                            candidates.append(item)
                        dirs.remove(name)
                for name in files:
                    if name in names or Path(name).suffix.lower() in suffixes:
                        item = self._candidate(base_path / name, "metadata_junk", minimum_age)
                        if item:
                            candidates.append(item)

        cache = rules["historical_engine_cache"]
        if cache.get("enabled", True):
            names = set(cache.get("directory_names", []))
            minimum_age = float(cache["minimum_age_days"])
            for scan_root in self.scan_roots:
                for base, dirs, _files in os.walk(scan_root, followlinks=False):
                    base_path = Path(base)
                    dirs[:] = [name for name in dirs if not (base_path / name).is_symlink()]
                    for name in list(dirs):
                        if name in names:
                            item = self._candidate(base_path / name, "historical_engine_cache", minimum_age)
                            if item:
                                candidates.append(item)
                            dirs.remove(name)

        temp = rules["run_temp"]
        if temp.get("enabled", True):
            names = set(temp.get("directory_names", []))
            minimum_age = float(temp["minimum_age_days"])
            for run_dir in self.run_dirs.values():
                for base, dirs, _files in os.walk(run_dir, followlinks=False):
                    base_path = Path(base)
                    dirs[:] = [name for name in dirs if not (base_path / name).is_symlink()]
                    for name in list(dirs):
                        if name in names:
                            item = self._candidate(base_path / name, "run_temp", minimum_age)
                            if item:
                                candidates.append(item)
                            dirs.remove(name)

        previews = rules["superseded_previews"]
        if previews.get("enabled", True):
            segment = previews["path_segment"]
            suffixes = set(previews.get("file_suffixes", []))
            status_terms = previews.get("status_contains_any", [])
            minimum_age = float(previews["minimum_age_days"])
            for run_id, run_dir in self.run_dirs.items():
                metadata = self.run_metadata.get(run_id, {})
                status = metadata.get("status", "").lower()
                if not any(term.lower() in status for term in status_terms):
                    continue
                for path in run_dir.rglob("*"):
                    if not path.is_file() or path.is_symlink():
                        continue
                    rel_parts = path.relative_to(run_dir).parts
                    if segment not in rel_parts or path.suffix.lower() not in suffixes:
                        continue
                    item = self._candidate(path, "superseded_previews", minimum_age)
                    if item:
                        candidates.append(item)

        old_previews = rules["old_non_current_previews"]
        if old_previews.get("enabled", True):
            segment = old_previews["path_segment"]
            suffixes = set(old_previews.get("file_suffixes", []))
            minimum_age = float(old_previews["minimum_age_days"])
            for run_dir in self.run_dirs.values():
                for path in run_dir.rglob("*"):
                    if not path.is_file() or path.is_symlink():
                        continue
                    rel_parts = path.relative_to(run_dir).parts
                    if segment not in rel_parts or path.suffix.lower() not in suffixes:
                        continue
                    item = self._candidate(path, "old_non_current_previews", minimum_age)
                    if item:
                        candidates.append(item)

        return self._remove_overlaps(candidates)

    def review(self) -> dict:
        """Report large files and exact duplicates, but never auto-select them."""
        settings = self.policy.get("review_only", {})
        large_limit = int(settings.get("large_file_threshold_mib", 100)) * 1024 * 1024
        duplicate_limit = int(settings.get("duplicate_file_threshold_mib", 20)) * 1024 * 1024
        files: list[Path] = []
        for scan_root in self.scan_roots:
            for path in scan_root.rglob("*"):
                if path.is_file() and not path.is_symlink() and not is_relative_to(path.resolve(), self.quarantine):
                    files.append(path.resolve())
        large = [
            {"path": path.relative_to(self.root).as_posix(), "size_bytes": path.stat().st_size}
            for path in files if path.stat().st_size >= large_limit
        ]
        by_size: dict[int, list[Path]] = {}
        for path in files:
            size = path.stat().st_size
            if size >= duplicate_limit:
                by_size.setdefault(size, []).append(path)
        duplicate_groups = []
        for size, same_size in sorted(by_size.items(), reverse=True):
            if len(same_size) < 2:
                continue
            by_digest: dict[str, list[Path]] = {}
            for path in same_size:
                by_digest.setdefault(path_digest(path), []).append(path)
            for digest, matches in by_digest.items():
                if len(matches) > 1:
                    duplicate_groups.append({
                        "sha256": digest,
                        "size_bytes_each": size,
                        "paths": [path.relative_to(self.root).as_posix() for path in sorted(matches)],
                    })
        return {"large_files": sorted(large, key=lambda item: (-item["size_bytes"], item["path"])), "duplicate_groups": duplicate_groups}

    def report(self, include_review: bool = False) -> dict:
        candidates = self.scan()
        report = {
            "schema_version": 1,
            "generated_at": self.now.isoformat(timespec="seconds"),
            "mode": "dry_run",
            "candidate_count": len(candidates),
            "candidate_bytes": sum(item.size_bytes for item in candidates),
            "candidates": [asdict(item) for item in candidates],
            "protected_current_targets": sorted(
                path.relative_to(self.root).as_posix()
                for path in self.current_targets if is_relative_to(path, self.root)
            ),
        }
        if include_review:
            report["review_only"] = self.review()
        return report

    def collect(self, apply: bool) -> dict:
        report = self.report(include_review=False)
        if not apply or not report["candidates"]:
            report["mode"] = "dry_run" if not apply else "applied"
            report["moved_count"] = 0
            return report
        batch_id = self.now.strftime("%Y-%m-%d_%H%M%S")
        batch_dir = self.quarantine / batch_id
        if batch_dir.exists():
            raise FileExistsError(f"quarantine batch already exists: {batch_dir}")
        manifest_path = batch_dir / "manifest.json"
        entries = []
        for item in report["candidates"]:
            source = (self.root / item["path"]).resolve()
            entries.append({**item, "sha256": path_digest(source), "moved": False})
        manifest = {
            "schema_version": 1,
            "project": "Red Horizon 3D",
            "created_at": self.now.isoformat(timespec="seconds"),
            "state": "moving",
            "policy": self.policy_path.relative_to(self.root).as_posix(),
            "entries": entries,
        }
        atomic_json(manifest_path, manifest)
        for entry in entries:
            source = (self.root / entry["path"]).resolve()
            if not source.exists():
                entry["error"] = "source disappeared before move"
                atomic_json(manifest_path, manifest)
                continue
            destination = batch_dir / "files" / entry["path"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                entry["error"] = "destination collision"
                atomic_json(manifest_path, manifest)
                continue
            shutil.move(str(source), str(destination))
            entry["moved"] = True
            atomic_json(manifest_path, manifest)
        manifest["state"] = "quarantined"
        manifest["completed_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        atomic_json(manifest_path, manifest)
        report.update({
            "mode": "applied",
            "batch_id": batch_id,
            "manifest": manifest_path.relative_to(self.root).as_posix(),
            "moved_count": sum(bool(entry["moved"]) for entry in entries),
        })
        return report

    def restore(self, batch_id: str, apply: bool) -> dict:
        if not BATCH_PATTERN.fullmatch(batch_id):
            raise ValueError("invalid quarantine batch id")
        batch_dir = (self.quarantine / batch_id).resolve()
        if not is_relative_to(batch_dir, self.quarantine) or not batch_dir.is_dir():
            raise FileNotFoundError(f"quarantine batch not found: {batch_id}")
        manifest_path = batch_dir / "manifest.json"
        manifest = load_json(manifest_path)
        restored = []
        collisions = []
        for entry in manifest.get("entries", []):
            if not entry.get("moved"):
                continue
            source = batch_dir / "files" / entry["path"]
            destination = (self.root / entry["path"]).resolve()
            if not is_relative_to(destination, self.root) or is_relative_to(destination, self.quarantine):
                collisions.append({"path": entry["path"], "reason": "unsafe destination"})
                continue
            if destination.exists():
                collisions.append({"path": entry["path"], "reason": "destination exists"})
                continue
            if not source.exists():
                collisions.append({"path": entry["path"], "reason": "quarantined file missing"})
                continue
            if apply:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(destination))
                entry["restored_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
            restored.append(entry["path"])
        if apply:
            manifest["state"] = "restored" if not collisions else "partially_restored"
            atomic_json(manifest_path, manifest)
        return {"mode": "applied" if apply else "dry_run", "batch_id": batch_id, "restored": restored, "collisions": collisions}

    def trash_expired(self, apply: bool) -> dict:
        self.validate()
        if platform.system() != "Darwin":
            raise RuntimeError("trash-expired is limited to macOS so files remain recoverable")
        retention = int(self.policy["quarantine_retention_days"])
        eligible = []
        if self.quarantine.exists():
            for batch_dir in sorted(self.quarantine.iterdir()):
                if not batch_dir.is_dir() or not BATCH_PATTERN.fullmatch(batch_dir.name):
                    continue
                manifest_path = batch_dir / "manifest.json"
                if not manifest_path.exists():
                    continue
                manifest = load_json(manifest_path)
                created = datetime.fromisoformat(manifest["created_at"])
                age_days = (self.now - created).total_seconds() / 86400.0
                if age_days >= retention:
                    eligible.append({"batch_id": batch_dir.name, "age_days": round(age_days, 2)})
        moved = []
        if apply and eligible:
            trash_root = Path.home() / ".Trash" / "Red Horizon 3D cleanup"
            trash_root.mkdir(parents=True, exist_ok=True)
            for item in eligible:
                source = self.quarantine / item["batch_id"]
                destination = trash_root / item["batch_id"]
                if destination.exists():
                    item["error"] = "Trash destination already exists"
                    continue
                shutil.move(str(source), str(destination))
                moved.append(item["batch_id"])
        return {
            "mode": "applied" if apply else "dry_run",
            "retention_days": retention,
            "eligible": eligible,
            "moved_to_macos_trash": moved,
        }


def emit(payload: dict, json_out: Path | None = None) -> None:
    if json_out:
        atomic_json(json_out.resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if "candidate_count" in payload:
        print(f"\n候选：{payload['candidate_count']} 项，{human_size(payload['candidate_bytes'])}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Red Horizon 3D 可恢复安全清理")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="只扫描，不移动任何文件")
    scan.add_argument("--include-review", action="store_true", help="同时列出大文件和重复文件供人工复核")
    scan.add_argument("--json-out", type=Path)
    collect = sub.add_parser("collect", help="把自动候选移入项目隔离区；默认仍为演练")
    collect.add_argument("--apply", action="store_true", help="实际执行隔离")
    collect.add_argument("--json-out", type=Path)
    restore = sub.add_parser("restore", help="从项目隔离区恢复一个批次")
    restore.add_argument("batch_id")
    restore.add_argument("--apply", action="store_true", help="实际执行恢复")
    restore.add_argument("--json-out", type=Path)
    trash = sub.add_parser("trash-expired", help="把超过保留期的隔离批次移到 macOS 废纸篓")
    trash.add_argument("--apply", action="store_true", help="实际移到废纸篓")
    trash.add_argument("--json-out", type=Path)
    validate = sub.add_parser("validate-policy", help="检查策略路径与安全边界")
    validate.add_argument("--json-out", type=Path)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        project = CleanupProject()
        if args.command == "scan":
            payload = project.report(include_review=args.include_review)
        elif args.command == "collect":
            payload = project.collect(apply=args.apply)
        elif args.command == "restore":
            payload = project.restore(args.batch_id, apply=args.apply)
        elif args.command == "trash-expired":
            payload = project.trash_expired(apply=args.apply)
        else:
            project.validate()
            payload = {
                "valid": True,
                "project": str(project.root),
                "policy": str(project.policy_path),
                "scan_roots": [str(path) for path in project.scan_roots],
                "quarantine": str(project.quarantine),
                "protected_current_targets": len(project.current_targets),
                "protected_primary_outputs": len(project.primary_outputs),
            }
        emit(payload, getattr(args, "json_out", None))
        if payload.get("collisions"):
            return 2
        return 0
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
