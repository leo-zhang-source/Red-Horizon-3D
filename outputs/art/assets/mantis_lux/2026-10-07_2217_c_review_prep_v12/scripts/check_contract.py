"""Static, read-only audit of the frozen v11 blockout contract.

This does not inspect a .blend file or confer C acceptance.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
V11 = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11"
MEASUREMENT_NOTES_SHA256 = "77a8423dac32fe503acd1be70b96599dd0ab498fdd8ff158fae315a8a2ecacca"


def read(relative: str):
    return json.loads((V11 / relative).read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    contract = read("data/task_contract.json")
    source = read("data/source_manifest.json")
    snapshot = read("data/source_snapshot.json")
    auth = read("data/user_authorization.json")
    control = json.loads((ROOT / "config/blender_workflow_control.json").read_text(encoding="utf-8"))
    names = {row["name"] for row in source["objects"]}
    removed = set(contract["removed_source_objects"])
    protected = set(contract["protected_source_objects"])
    checks = {
        "v06_input_hash": sha(ROOT / contract["input"]["path"]) == contract["input"]["sha256"],
        "v09_v10_design_hashes": all(sha(ROOT / item["path"]) == item["sha256"] for item in auth["confirmed_designs"]),
        "measurement_notes_hash": sha(V11 / "reports/MEASUREMENT_NOTES.md") == MEASUREMENT_NOTES_SHA256,
        "full_object_partition": not (removed & protected) and names == removed | protected,
        "source_snapshot_same_names": names == set(snapshot["objects"]),
        "scope_and_phase": control["project_phase"] == "blockout" and contract["scope_revision"] == auth["scope_revision"],
        "mother_writer_is_A": control["mother_scene_writer"] == contract["thread_id"],
    }
    record_issues = []
    if control.get("frozen_candidate_record") and "2026-10-06_2216_propulsion_rework_v08" in control["frozen_candidate_record"]:
        record_issues.append("control.frozen_candidate_record points at withdrawn v08; it is not a C input")
    if control.get("C_thread") is None:
        record_issues.append("C chat is not yet registered in the control record")
    if not any(item.get("role") == "C" for item in control.get("tasks", {}).values()):
        record_issues.append("C read-only inspection task/command is not yet registered")
    record_issues.extend([
        "v11 source_snapshot omits FONT curve/text data; C must compare the v06 and fixed candidate .blend directly",
        "full motion sweep and future barrage clearance are deferred; entrance clearance still requires a scene/image review",
    ])
    result = {
        "status": "contract_prepared_only",
        "checks": checks,
        "counts": {
            "source_objects": len(names),
            "removed": len(removed),
            "protected": len(protected),
            "protected_font_objects": sum(snapshot["objects"][name]["type"] == "FONT" for name in protected),
            "removed_groups": dict(Counter(name.split(".")[0] for name in removed)),
        },
        "record_issues": record_issues,
        "C_thread_at_audit": control.get("C_thread"),
        "frozen_candidate_record_at_audit": control.get("frozen_candidate_record"),
        "model_inspected": False,
        "v11_candidate_record_at_audit": read("data/state.json")["candidate"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
