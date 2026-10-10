#!/usr/bin/env python3
"""Read-only B47 integrity, E0 inference, and G0 original-license comparison."""

import ast
import hashlib
import json
from pathlib import Path


def root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B47 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B31 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31"


def data(path: Path):
    return json.loads(path.read_text())


def sha(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


handoff = data(B47 / "data/fixed_handoff.json")
mismatches = []
for group in ("files", "inputs", "runtime_inputs"):
    for item in handoff[group]:
        path = Path(item["path"])
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() or sha(path) != item["sha256"]:
            mismatches.append({"group": group, "path": item["path"]})

gmap = data(B47 / "data/G0_reference_map.json")
original = data(B38 / "data/internal_joint_scope.json")["licenses"]
manifest = data(B38 / "data/scene_manifest.json")["owned_objects"]
reference_world = data(B31 / "data/full_actual_geometry.json")["current"]
license_checks = []
for index, row in enumerate(gmap["licenses"]):
    old = original[index]
    name = old["raw_reference"]["object"]
    parent = manifest[name]["parent"]
    expected_pose = "Y*Q*D(ref_world)" if parent == "B14.laser.pitch" else "Y*D(ref_world)"
    vertices = reference_world[name]["vertices"]
    triangles = reference_world[name]["triangles"]
    license_checks.append({
        "index": index,
        "pair": old["pair"],
        "original_exact_match": row["original_license"] == old,
        "original_frame_present": "frame" in old,
        "mapped_original_frame_flag_correct": row["original_frame_present"] == ("frame" in old),
        "reference_object": name,
        "reference_world_vertices_and_triangles_present": bool(vertices) and bool(triangles),
        "reference_source_matches": row["reference_geometry"]["object"] == name
            and row["reference_geometry"]["coordinates"] == "frozen world"
            and row["reference_geometry"]["vertex_field"] == "vertices"
            and row["reference_geometry"]["triangles_field"] == "triangles",
        "raw_translation_preserved": row["reference_to_neutral"]["xyz"]
            == old["raw_reference"]["translation"] == [0, -16, -14],
        "source_parent_matches": row["source_parent"] == parent,
        "neutral_parent_matches": row["neutral_parent"] == parent,
        "expected_pose": expected_pose,
        "pose_expression_matches": row["reference_to_pose_expression"] == expected_pose,
        "signed_X_preserved": row["signed_X"]["side"] == old["side"]
            and row["signed_X"]["interval_original"] == old["signed_x_interval"]
            and row["signed_X"]["neutral_definition"] == "side * world_X",
        "derived_frame": row["derived_frame"],
        "actual_geometry_unrun": row["actual_coordinate_validation"].startswith("not_run"),
    })

before = data(B47 / "data/neutral_snapshot_before.json")
after = data(B47 / "data/neutral_snapshot_after.json")
frozen = data(B38 / "data/reopened_snapshot_r3.json")
integrity = data(B47 / "data/e0_input_integrity.json")
integrity_checks = {}
for phase in ("before", "after"):
    entries = integrity[phase]["entries"]
    integrity_checks[phase] = {
        "count": len(entries),
        "all_expected_actual_match": all(
            item["same"] and item["expected_sha256"] == item["actual_sha256"]
            for item in entries
        ),
        "unique_paths": len({item["path"] for item in entries}) == len(entries),
    }

capture = data(B47 / "data/e0_capture.json")
supervisor = data(B47 / "data/e0_supervisor_result.json")
nodes = data(B47 / "data/e0_node_audit.json")
archive = data(B47 / "data/source_archive_index.json")
capture_script = (B47 / "scripts/capture_e0.py").read_text()
tree = ast.parse(capture_script)
stored_attributes = sorted({
    target.attr
    for node in ast.walk(tree)
    for target in getattr(node, "targets", [])
    if isinstance(target, ast.Attribute)
})
node_ids = [node["id"] for node in nodes["nodes"]]
source_matches = []
for item in archive["files"]:
    path = ROOT / item["path"]
    source_matches.append(path.is_file() and sha(path) == item["sha256"])

audit = {
    "mode": "read_only_static_review",
    "handoff_sha256": sha(B47 / "data/fixed_handoff.json"),
    "fixed_counts": {key: len(handoff[key]) for key in ("files", "inputs", "runtime_inputs")},
    "fixed_sha_mismatches": mismatches,
    "license_count": len(original),
    "mapped_license_count": len(license_checks),
    "license_checks": license_checks,
    "original_missing_frame_indices": [i for i, old in enumerate(original) if "frame" not in old],
    "original_masks_unchanged": gmap["changed_original_mask_fields"] is False,
    "neutral_snapshot_before_equals_after": before == after,
    "neutral_snapshot_equals_B38_R3": before == frozen,
    "integrity": integrity_checks,
    "capture_completed": capture["capture_completed"],
    "capture_errors": capture["errors"],
    "capture_protection": capture["protection"],
    "capture_continuous_error_proven": capture["continuous_error_proven"],
    "supervisor": supervisor,
    "node_ids": node_ids,
    "all_node_accuracy_unknown": all(x["accuracy"] == "unknown" for x in nodes["nodes"]),
    "all_node_actual_binary_equivalence_unknown": all(
        x["actual_binary_operation_equivalence"] == "unknown" for x in nodes["nodes"]
    ),
    "archived_source_count": len(source_matches),
    "all_archived_source_SHA_match": all(source_matches),
    "capture_script_stored_attributes": stored_attributes,
    "capture_script_no_bpy_ops": "bpy.ops" not in capture_script,
    "capture_script_no_angle_setter": "rotation_euler=" not in capture_script,
    "capture_script_no_geometry_solver": "math.radians" not in capture_script,
}
(RUN / "data/static_e0_g0_audit.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2) + "\n"
)
summary = {k: v for k, v in audit.items() if k not in ("license_checks", "supervisor", "capture_protection")}
print(json.dumps(summary, ensure_ascii=False))
assert not mismatches
assert audit["fixed_counts"] == {"files": 41, "inputs": 427, "runtime_inputs": 2}
assert len(original) == len(license_checks) == 10
assert all(
    v is True
    for row in license_checks
    for k, v in row.items()
    if k != "original_frame_present"
    and k.endswith(("_match", "_matches", "_preserved", "_present", "_correct", "_unrun"))
)
assert audit["original_missing_frame_indices"] == [4, 9]
assert audit["neutral_snapshot_before_equals_after"] and audit["neutral_snapshot_equals_B38_R3"]
assert all(v["count"] == 428 and v["all_expected_actual_match"] and v["unique_paths"] for v in integrity_checks.values())
assert capture["capture_completed"] and not capture["errors"] and not capture["continuous_error_proven"]
assert supervisor["exit_code"] == 0 and supervisor["capture_completed"] and not supervisor["retry"]
assert all(source_matches) and len(source_matches) == 8
assert audit["all_node_accuracy_unknown"] and audit["all_node_actual_binary_equivalence_unknown"]
assert audit["capture_script_no_bpy_ops"] and audit["capture_script_no_angle_setter"]
