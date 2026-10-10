#!/usr/bin/env python3
"""Independent frozen-document audit; no model or geometry construction."""

import hashlib
import json
import struct
from decimal import Decimal
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B51 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2157_main_support_revision_proposal_v51"
B34 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text())


handoff_path = B51 / "data/fixed_handoff.json"
expected_handoff = "b5f2332260d7d8aa1000f6f8466220052c525f0f50aee4aa22ef550b71de48bb"
assert sha(handoff_path) == expected_handoff
handoff = read(handoff_path)
assert len(handoff["files"]) == 33 and len(handoff["inputs"]) == 26
bad = []
for group in ("files", "inputs"):
    for row in handoff[group]:
        path = ROOT / row["path"]
        if not path.is_file() or sha(path) != row["sha256"]:
            bad.append({"group": group, "path": row["path"]})
assert not bad, bad

source = read(B34 / "data/proposed_parameters.json")
changes = read(B51 / "data/proposed_changes.json")
manifest = read(B38 / "data/scene_manifest.json")
proposal_manifest = read(B51 / "data/scene_manifest.json")
actual = manifest["owned_objects"]
assert len(actual) == 25
meshes = {name for name, row in actual.items() if row["type"] == "MESH"}
roots = {name for name, row in actual.items() if row["type"] == "EMPTY"}
assert len(meshes) == 22 and roots == {"B14.laser.platform", "B14.laser.yaw", "B14.laser.pitch"}
assert len(manifest["protected_object_ids"]) == 1913
expected_changed = {"B14.laser.fitted_plinth", "B14.laser.foundation", "B21.laser.support.yaw_bridge",
                    "B14.laser.yoke.-1", "B14.laser.yoke.1"}
assert {r["id"] for r in changes["changes"]} == expected_changed
assert set(proposal_manifest["modified_ids"]) == expected_changed
assert proposal_manifest["new_ids"] == proposal_manifest["deleted_ids"] == []
assert proposal_manifest["actual_manifest_sha256"] == sha(B38 / "data/scene_manifest.json")
assert len(meshes - expected_changed) == 17

source_values = {
    "fixed_seat.upper_planes": source["fixed_seat"]["upper_planes"],
    "foundation.z": source["foundation"]["z"],
    "yaw_frame.ellipse": source["yaw_frame"]["ellipse"],
    "yokes.yz_profile": source["yokes"]["yz_profile"],
}
for row in changes["changes"]:
    assert row["id"] in meshes
    assert row["before"] == source_values[row["field"]]
seat = changes["changes"][0]
assert seat["id"] == "B14.laser.fitted_plinth"
for label in source["fixed_seat"]["upper_planes"]:
    before, after = seat["before"][label], seat["after"][label]
    assert before[:2] == after[:2]
    assert Decimal(str(before[2])) - Decimal(str(after[2])) == Decimal("6.5")
foundation = next(row for row in changes["changes"] if row["id"] == "B14.laser.foundation")
assert foundation["after"] == {"bottom": "max(74.0, S(x,y)+0.5)", "top": 83.0}
frame = next(row for row in changes["changes"] if row["id"] == "B21.laser.support.yaw_bridge")
assert frame["after"]["z"] == source["yaw_frame"]["z"]
assert "regular 64-gon radius 35" in frame["after"]["planar_domain"]
assert "rectangle [-60,60] x [-799,-779]" in frame["after"]["planar_domain"]
assert "exact same phase as original bearing" in frame["after"]["polygon_phase"]
for row in changes["changes"]:
    if "yoke." in row["id"]:
        assert row["after"][0:2] == [[-799, 87.5], [-779, 87.5]]
        assert len(row["after"]) == 9

unchanged = changes["unchanged"]
assert unchanged["body_ids"] == source["body_ids"] and len(unchanged["body_ids"]) == 9
assert set(unchanged["body_ids"]) <= meshes - expected_changed
assert unchanged["body_delta_from_B24"] == source["body_delta_from_B24"]
assert unchanged["shaft_delta_from_B24"] == source["shaft_delta_from_B24"]
assert unchanged["world_yaw"] == source["world_yaw"] and unchanged["pitch"] == source["pitch"]
assert unchanged["fixed_seat_footprint"] == source["fixed_seat"]["footprint"]
assert unchanged["fixed_seat_bottom_gap"] == source["fixed_seat"]["bottom_gap"]
assert unchanged["fixed_seat_floor_upper_minimum"] == source["fixed_seat"]["floor_upper_minimum"]
assert unchanged["fixed_seat_max_allowed_vertical_solid_thickness"] == source["fixed_seat"]["max_allowed_vertical_solid_thickness"]
assert unchanged["foundation_radii"] == source["foundation"]["radii"]
assert unchanged["bearing"]["cross_section_radius_z"] == source["bearing"]["cross_section_radius_z"]
assert unchanged["inlay"]["radii"] == [33, 35] and unchanged["inlay"]["z"] == [84, 84.5]
assert unchanged["yoke_x_intervals"] == source["yokes"]["x_intervals"]
assert unchanged["yoke_contact_patches"] == source["yokes"]["contact_patches"]
assert unchanged["foundation_partial_contact_fraction_min"] == source["interfaces"]["foundation_partial_contact_fraction_min"] == 0.55
assert unchanged["interface_area_tolerance_fraction"] == source["interfaces"]["area_tolerance_fraction"] == 0.01
assert unchanged["license_count"] == len(read(B38 / "data/internal_joint_scope.json")["licenses"]) == 10
assert unchanged["new_ids"] == unchanged["removed_ids"] == []
assert [(actual[name]["matrix"][3], actual[name]["matrix"][7], actual[name]["matrix"][11]) for name in
        ("B14.laser.platform", "B14.laser.yaw", "B14.laser.pitch")] == [
            (0.0, -789.0, 62.76020431518555), (0.0, -789.0, 84.5), (0.0, -752.0, 116.0)]

old_actual = Decimal(str(changes["interface_scope_decisions_required"]["frame_contact"]["old_actual_total"]))
new_nominal = Decimal(str(changes["interface_scope_decisions_required"]["frame_contact"]["proposed_nominal_total_from_B34"]))
assert new_nominal == Decimal(str(source["interfaces"]["bearing_top_total_gross_area"]))
old_band = (old_actual * Decimal("0.99"), old_actual * Decimal("1.01"))
assert new_nominal > old_band[1]
assert changes["interface_scope_decisions_required"]["foundation_seat_contact"]["old_actual_planar_area"] == 2056.839754
b43 = read(B43 / "data/interfaces.json")
neutral = {(row["interface"], row["pose"]): row for row in b43["checks"] if row["pose"] == 0}
assert abs(neutral[("bearing-frame total", 0)]["area_m2"] - float(old_actual)) < 0.000001
assert abs(neutral[("seat-foundation direct support", 0)]["area_m2"] - 2056.839754) < 0.000001
assert abs(neutral[("foundation direct contact fraction", 0)]["area_m2"] - 0.5961502927703749) < 0.000001
joint = read(B38 / "data/internal_joint_scope.json")
affected_old_pair_proofs = [row for row in joint["pair_proofs"] if set(row["pair"]) & expected_changed]
assert joint["all_pairs"] == len(joint["pair_proofs"]) == 231
assert len(affected_old_pair_proofs) == 95
stale_old_regions = [row for row in affected_old_pair_proofs
                     if "Z80.5 actual plateau" in row.get("region", "")
                     or "rotated ellipse" in row.get("region", "")]
assert len(stale_old_regions) >= 3
affected_ledger = {
    "source": str((B38 / "data/internal_joint_scope.json").relative_to(ROOT)),
    "source_sha256": sha(B38 / "data/internal_joint_scope.json"),
    "rule": "A source pair_proof is invalidated for B51 when either original pair ID is among the five proposed changed mesh IDs.",
    "changed_mesh_ids": sorted(expected_changed),
    "old_pair_proofs_total": len(joint["pair_proofs"]),
    "affected_count": len(affected_old_pair_proofs),
    "unaffected_count_conditional_on_full_identity": len(joint["pair_proofs"]) - len(affected_old_pair_proofs),
    "affected_rows": [{"source_index_0based": i, "pair": row["pair"], "changed_members": sorted(set(row["pair"]) & expected_changed),
                       "old_kind": row["kind"], "old_region": row.get("region")}
                      for i, row in enumerate(joint["pair_proofs"]) if set(row["pair"]) & expected_changed],
    "limit": "Original ten license records and reference solids remain immutable; this ledger marks geometry-specific old proof applicability only."
}
(RUN / "data/affected_old_pair_proofs.json").write_text(json.dumps(affected_ledger, ensure_ascii=False, indent=2) + "\n")

diagrams = []
for name in ("side_plan", "low_aft_plan"):
    path = B51 / f"renders/preview/{name}.png"
    header = path.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", header[16:24])
    assert (width, height) == (1800, 950)
    diagrams.append({"path": str(path.relative_to(ROOT)), "sha256": sha(path),
                     "pixels": [width, height], "visually_opened_by_C": True})

result = {
    "status": "static_source_differential_pass_with_scope_decisions_pending",
    "fixed_handoff_sha256": expected_handoff,
    "binding_count": {"files": 33, "inputs": 26, "total": 59},
    "binding_mismatches": bad,
    "changed_mesh_ids": sorted(expected_changed),
    "unchanged_mesh_count": 17,
    "unchanged_root_count": 3,
    "protected_non_target_count": 1913,
    "optical_body_ids_unchanged": 9,
    "original_license_count_unchanged": 10,
    "old_actual_frame_contact_m2": str(old_actual),
    "old_actual_frame_one_percent_band_m2": [str(x) for x in old_band],
    "new_proposed_nominal_frame_target_m2": str(new_nominal),
    "target_excess_over_old_upper_band_m2": str(new_nominal - old_band[1]),
    "nominal_target_increase_percent_of_old_actual": str((new_nominal / old_actual - 1) * 100),
    "old_actual_seat_foundation_contact_m2": neutral[("seat-foundation direct support", 0)]["area_m2"],
    "old_actual_contact_fraction": neutral[("foundation direct contact fraction", 0)]["area_m2"],
    "old_pair_proofs_involving_changed_meshes": len(affected_old_pair_proofs),
    "old_pair_proofs_total": len(joint["pair_proofs"]),
    "affected_old_pair_proofs_ledger": "data/affected_old_pair_proofs.json",
    "stale_interface_region_examples": stale_old_regions,
    "diagrams": diagrams,
    "B43_interfaces_sha256": sha(B43 / "data/interfaces.json"),
    "limit": "Static document, frozen JSON field and image inspection only; no new model or geometry result.",
}
(RUN / "data/static_audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"status": result["status"], "bindings": result["binding_count"],
                  "changed": len(expected_changed), "old_band": result["old_actual_frame_one_percent_band_m2"],
                  "new_nominal": result["new_proposed_nominal_frame_target_m2"]}, sort_keys=True))
