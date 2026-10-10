#!/usr/bin/env python3
"""Read-only original-license and derived-frame check; no geometry operations."""

import json
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B47 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47"
scope = json.loads((B38 / "data/internal_joint_scope.json").read_text())
manifest = json.loads((B38 / "data/scene_manifest.json").read_text())["owned_objects"]
mapping = json.loads((B47 / "data/G0_reference_map.json").read_text())
original, rows = scope["licenses"], mapping["licenses"]
assert len(original) == len(rows) == 10
assert mapping["changed_original_mask_fields"] is False
checked = []
for i, (license_row, row) in enumerate(zip(original, rows)):
    assert row["original_license"] == license_row, i
    ref = license_row["raw_reference"]["object"]
    assert row["reference_geometry"]["object"] == ref
    assert row["reference_to_neutral"] == {"operation": "translate_world", "xyz": [0, -16, -14]}
    assert row["source_parent"] == row["neutral_parent"] == manifest[ref]["parent"]
    assert row["signed_X"]["neutral_definition"] == "side * world_X"
    assert row["signed_X"]["side"] == license_row["side"]
    assert row["signed_X"]["interval_original"] == license_row["signed_x_interval"]
    is_trim = "yoke_trim" in ref
    assert is_trim == (i in (4, 9))
    if is_trim:
        assert "frame" not in license_row
        assert row["source_parent"] == "B14.laser.yaw"
        assert row["reference_to_pose_expression"] == "Y*D(ref_world)"
        assert row["mask_reference_motion"] == "yaw_only"
        assert row["derived_frame"] == "shared yaw only"
        assert row["original_frame_present"] is False
    else:
        assert row["source_parent"] == "B14.laser.pitch"
        assert row["reference_to_pose_expression"] == "Y*Q*D(ref_world)"
        assert row["mask_reference_motion"] == "pitch_with_yaw"
        assert row["derived_frame"] == "shared yaw, with pitch for reference"
        assert row["original_frame_present"] is True
    checked.append({"index": i, "reference": ref, "pair": license_row["pair"],
                    "motion": row["mask_reference_motion"], "original_frame_present": row["original_frame_present"]})

result = {"status": "source_license_and_symbolic_frame_match", "original_licenses_unchanged": 10,
          "trim_derived_yaw_only": 2, "pitch_references": 8, "rows": checked,
          "limit": "Static source and symbolic-frame check; no pose transform, Mask, or geometry evaluated."}
(RUN / "data/license_frame_check.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: result[k] for k in ("status", "original_licenses_unchanged", "trim_derived_yaw_only", "pitch_references")}))
