"""Read-only integrity check for the fixed A -> C v11 blockout handoff."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
V11 = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11"
HANDOFF = json.loads((V11 / "data/c_handoff.json").read_text(encoding="utf-8"))
CONTROL = json.loads((ROOT / "config/blender_workflow_control.json").read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def main() -> int:
    items = [HANDOFF["candidate"], HANDOFF["source"], HANDOFF["author_check"], *HANDOFF["previews"]]
    results = []
    for item in items:
        path = ROOT / item["path"]
        actual = digest(path) if path.is_file() else None
        results.append({"path": item["path"], "match": actual == item["sha256"], "actual": actual})
    task = CONTROL.get("tasks", {}).get(HANDOFF["task_id"], {})
    script = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2217_c_review_prep_v12/scripts/check_scene_readonly.py"
    checks = {
        "C_thread": CONTROL.get("C_thread") == HANDOFF["C_thread"],
        "project_phase": CONTROL.get("project_phase") == "blockout",
        "mother_writer_A": CONTROL.get("mother_scene_writer") == CONTROL.get("A_thread"),
        "frozen_record": CONTROL.get("frozen_candidate_record") == "outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11/data/c_handoff.json",
        "C_task_role_operation": task.get("role") == "C" and task.get("operation") == "check" and task.get("thread_id") == HANDOFF["C_thread"],
        "registered_script": any(row.get("path") == str(script.relative_to(ROOT)) and row.get("sha256") == digest(script) for row in task.get("inputs", [])),
        "candidate_in_registered_inputs": any(row.get("path") == HANDOFF["candidate"]["path"] and row.get("sha256") == HANDOFF["candidate"]["sha256"] for row in task.get("inputs", [])),
    }
    result = {"fixed_candidate": HANDOFF["candidate"], "file_hashes": results, "control_checks": checks}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if all(row["match"] for row in results) and all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
