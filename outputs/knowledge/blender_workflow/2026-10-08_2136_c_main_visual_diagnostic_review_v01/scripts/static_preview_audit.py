#!/usr/bin/env python3
"""Independent read-only integrity and protection audit of B50 preview."""

import hashlib
import json
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B50 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2124_main_visual_diagnostic_v50"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


handoff = read(B50 / "data/fixed_handoff.json")
mismatches = []
for key in ("files", "inputs", "runtime_inputs"):
    for ref in handoff[key]:
        path = Path(ref["path"])
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() or sha(path) != ref["sha256"]:
            mismatches.append({"group": key, "path": ref["path"]})

images = read(B50 / "data/image_manifest.json")
image_checks = []
for item in images:
    path = ROOT / item["path"]
    image_checks.append({
        "view": item["view"],
        "path": item["path"],
        "sha_match": path.is_file() and sha(path) == item["sha256"],
        "png_signature": path.is_file() and path.open("rb").read(8) == b"\x89PNG\r\n\x1a\n",
        "dimensions": item["dimensions"],
    })

integrity = read(B50 / "data/input_integrity.json")
phase_checks = {}
for phase in ("before", "after"):
    entries = integrity[phase]["entries"]
    phase_checks[phase] = {
        "count": len(entries),
        "all_equal": all(item["same"] and item["expected_sha256"] == item["actual_sha256"] for item in entries),
        "unique_paths": len({item["path"] for item in entries}) == len(entries),
    }

snapshot_before = read(B50 / "data/snapshot_before.json")
snapshot_after = read(B50 / "data/snapshot_after.json")
snapshot_frozen = read(B38 / "data/reopened_snapshot_r3.json")
extended_before = read(B50 / "data/extended_before.json")
extended_after = read(B50 / "data/extended_after.json")
render = read(B50 / "data/render_result.json")
supervisor = read(B50 / "data/supervisor_result.json")
plan = read(B50 / "data/view_plan.json")
audit = {
    "mode": "read_only_static_plus_actual_image_view",
    "handoff_sha256": sha(B50 / "data/fixed_handoff.json"),
    "reference_counts": {key: len(handoff[key]) for key in ("files", "inputs", "runtime_inputs")},
    "reference_mismatches": mismatches,
    "image_checks": image_checks,
    "execution_bindings": phase_checks,
    "snapshot_before_equals_frozen_B38_R3": snapshot_before == snapshot_frozen,
    "snapshot_after_equals_before": snapshot_after == snapshot_before,
    "extended_original_scene_after_equals_before": extended_after == extended_before,
    "render_completed": render["completed"],
    "render_errors": render["errors"],
    "render_view_ids": [v["id"] for v in render["views"]],
    "render_original_protection_by_view": [v["original_protection_before_render"] for v in render["views"]],
    "render_full_snapshot_unchanged": render["full_snapshot_unchanged"],
    "render_extended_unchanged": render["extended_unchanged"],
    "render_temporary_camera_remaining": render["temporary_camera_remaining"],
    "render_root_setters": render["root_setters"],
    "render_model_saves": render["model_saves"],
    "render_candidate_sha_after": render["candidate_sha256_after"],
    "supervisor": supervisor,
    "view_plan": plan,
    "external_dependencies": read(B50 / "data/external_dependencies.json"),
}
(RUN / "data/static_preview_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({k: v for k, v in audit.items() if k not in ("supervisor", "view_plan")}, ensure_ascii=False))
assert not mismatches and audit["reference_counts"] == {"files": 38, "inputs": 470, "runtime_inputs": 2}
assert len(image_checks) == 3 and all(x["sha_match"] and x["png_signature"] and x["dimensions"] == [1200, 825] for x in image_checks)
assert all(x["count"] == 472 and x["all_equal"] and x["unique_paths"] for x in phase_checks.values())
assert audit["snapshot_before_equals_frozen_B38_R3"] and audit["snapshot_after_equals_before"]
assert audit["extended_original_scene_after_equals_before"]
assert render["completed"] and not render["errors"] and not render["temporary_camera_remaining"]
assert render["full_snapshot_unchanged"] and render["extended_unchanged"]
assert render["root_setters"] == 0 and render["model_saves"] == 0
assert [v["id"] for v in render["views"]] == ["main_side", "low_aft", "context"]
assert all(v["original_protection_before_render"] for v in render["views"])
assert supervisor["exit_code"] == 0 and supervisor["completed"] and supervisor["inputs_unchanged"] and not supervisor["retry"]
assert audit["external_dependencies"] == []
