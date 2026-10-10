#!/usr/bin/env python3
"""Move one misplaced historical run without changing its contents."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("Project root not found")


ROOT = project_root()
RUN = "2026-09-09_1642_robot_mac_controls_v01"
OLD = ROOT / "outputs" / RUN
NEW = ROOT / "outputs/game/levels/red_horizon_hangar/robot_arm" / RUN
MANIFEST = Path(__file__).resolve().parents[1] / "data/move_manifest.json"


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_hashes(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): hash_file(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def verify() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    actual = file_hashes(NEW)
    assert not OLD.exists(), f"Old location still exists: {OLD}"
    assert NEW.is_dir(), f"New location missing: {NEW}"
    assert actual == manifest["files_sha256"], "Moved files differ from input"
    for relative, expected in manifest["protected_sha256"].items():
        assert hash_file(ROOT / relative) == expected, f"Protected file changed: {relative}"
    print(json.dumps({"result": "passed", "moved_files": len(actual), "new_path": str(NEW.relative_to(ROOT))}, ensure_ascii=False))


def move() -> None:
    assert OLD.is_dir(), f"Source missing: {OLD}"
    assert not NEW.exists(), f"Destination already exists: {NEW}"
    assert NEW.parent.is_dir(), f"Destination parent missing: {NEW.parent}"
    assert not MANIFEST.exists(), f"Manifest already exists: {MANIFEST}"
    manifest = {
        "old_path": OLD.relative_to(ROOT).as_posix(),
        "new_path": NEW.relative_to(ROOT).as_posix(),
        "files_sha256": file_hashes(OLD),
        "protected_sha256": {
            relative: hash_file(ROOT / relative)
            for relative in ("godot_project/project.godot", "godot_project/main.tscn", "README.md")
        },
        "reason": "File the Mac robot-arm controls run with the other hangar robot-arm runs.",
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OLD.rename(NEW)
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("move", "verify"))
    args = parser.parse_args()
    (move if args.action == "move" else verify)()
