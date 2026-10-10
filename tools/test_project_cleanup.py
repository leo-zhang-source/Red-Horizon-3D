#!/usr/bin/env python3
"""Small filesystem regression test for the reversible cleanup workflow."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

from project_cleanup import CleanupProject


SOURCE_ROOT = Path(__file__).resolve().parents[1]


def write(path: Path, text: str = "fixture") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="red_horizon_cleanup_test_") as temporary:
        root = Path(temporary)
        write(root / "AGENTS.md")
        policy = json.loads((SOURCE_ROOT / "config" / "cleanup_policy.json").read_text(encoding="utf-8"))
        write(root / "config" / "cleanup_policy.json", json.dumps(policy))

        current_id = "2026-01-02_0100_current_v01"
        old_id = "2025-01-01_0100_superseded_v01"
        completed_id = "2025-01-02_0100_completed_v01"
        current_run = root / "outputs" / "game" / "systems" / "fixture" / current_id
        old_run = root / "outputs" / "game" / "systems" / "fixture" / old_id
        completed_run = root / "outputs" / "game" / "systems" / "fixture" / completed_id
        write(current_run / ".godot" / "current.cache")
        write(old_run / ".godot" / "old.cache")
        write(old_run / "temp" / "temporary.bin")
        write(old_run / "previews" / "old.avi")
        write(old_run / "previews" / "primary.mp4")
        write(old_run / "data" / ".godot" / "protected.cache")
        write(completed_run / "previews" / "old_completed.mov")
        write(root / ".DS_Store")

        registry = {
            "schema_version": 1,
            "current": {"fixture": current_id},
            "runs": {
                current_id: {"status": "completed", "primary_outputs": []},
                old_id: {"status": "superseded", "primary_outputs": ["previews/primary.mp4"]},
                completed_id: {"status": "completed", "primary_outputs": []},
            },
        }
        write(root / "docs" / "run_registry.json", json.dumps(registry))

        old_timestamp = time.time() - 200 * 86400
        for path in sorted(old_run.rglob("*"), reverse=True):
            os.utime(path, (old_timestamp, old_timestamp), follow_symlinks=False)
        os.utime(old_run, (old_timestamp, old_timestamp))
        for path in sorted(completed_run.rglob("*"), reverse=True):
            os.utime(path, (old_timestamp, old_timestamp), follow_symlinks=False)
        os.utime(completed_run, (old_timestamp, old_timestamp))

        project = CleanupProject(root=root, policy_path=root / "config" / "cleanup_policy.json")
        candidates = {item.path: item.rule for item in project.scan()}
        expected = {
            ".DS_Store": "metadata_junk",
            f"outputs/game/systems/fixture/{old_id}/.godot": "historical_engine_cache",
            f"outputs/game/systems/fixture/{old_id}/temp": "run_temp",
            f"outputs/game/systems/fixture/{old_id}/previews/old.avi": "superseded_previews",
            f"outputs/game/systems/fixture/{completed_id}/previews/old_completed.mov": "old_non_current_previews",
        }
        assert candidates == expected, (candidates, expected)
        assert not any(current_id in path for path in candidates)
        assert not any("primary.mp4" in path or "/data/" in path for path in candidates)

        collected = project.collect(apply=True)
        assert collected["moved_count"] == len(expected)
        assert not (root / ".DS_Store").exists()
        restored = project.restore(collected["batch_id"], apply=True)
        assert not restored["collisions"]
        assert set(restored["restored"]) == set(expected)
        assert all((root / path).exists() for path in expected)
        print(json.dumps({
            "status": "passed",
            "candidate_rules": expected,
            "collected": collected["moved_count"],
            "restored": len(restored["restored"]),
        }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
