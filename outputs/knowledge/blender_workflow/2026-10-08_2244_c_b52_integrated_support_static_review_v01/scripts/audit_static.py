"""Bounded, read-only B52 document/identity audit; never evaluates proposed geometry."""
import hashlib
import json
import signal
from pathlib import Path

signal.alarm(300)
ROOT = Path(__file__).resolve().parents[5]
assert (ROOT / "AGENTS.md").is_file(), ROOT
B52 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2223_integrated_support_proposal_v52"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B34 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43"
C51 = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2214_c_b51_support_proposal_review_v01"
OUT = Path(__file__).resolve().parents[1] / "data/static_audit.json"

def read(path):
    return json.loads(path.read_text())

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

fixed = read(B52 / "data/fixed_handoff.json")
bind = []
for kind in ("files", "inputs"):
    for row in fixed[kind]:
        path = ROOT / row["path"]
        actual = sha(path) if path.is_file() else None
        bind.append({"kind": kind, "path": row["path"], "expected": row["sha256"], "actual": actual, "match": actual == row["sha256"]})

source = read(B38 / "data/internal_joint_scope.json")
e = read(B52 / "data/evidence_invalidation.json")
c = read(C51 / "data/affected_old_pair_proofs.json")
manifest = read(B52 / "data/scene_manifest.json")
orig_manifest = read(B38 / "data/scene_manifest.json")
params = read(B52 / "data/proposed_parameters.json")
orig = read(B34 / "data/proposed_parameters.json")
targets = read(B52 / "data/interface_targets.json")
old = read(B43 / "data/interfaces.json")
changed = set(params["scope_ids"])
old_pairs = source["pair_proofs"]
expected_indices = [i for i,p in enumerate(old_pairs) if changed.intersection(p["pair"])]
invalid = e["invalidated_old_rows"]
conditional = e["conditional_rows"]
old_rows = [{k:v for k,v in row.items() if k in ("interface","pose","area_m2","expected_m2")} for row in old["checks"]]
original_25 = orig_manifest["owned_objects"]
entries = manifest["object_plan_entries"]
planned = {r["id"]:r for r in entries}
original_meshes = {id for id, r in original_25.items() if r["type"] == "MESH"}
original_roots = {id for id, r in original_25.items() if r["type"] != "MESH"}
checks = {
    "fixed_handoff_self_sha": sha(B52 / "data/fixed_handoff.json") == "64b4cca63bc8dd660cfceae9dff2925411d3a9fa6d9cbe7de614c6ba277e200d",
    "binding_count_38_41": len(fixed["files"]) == 38 and len(fixed["inputs"]) == 41,
    "all_79_binding_hashes": len(bind) == 79 and all(x["match"] for x in bind),
    "five_changed_exact": changed == set(manifest["changed_ids"]) == {"B14.laser.fitted_plinth","B14.laser.foundation","B21.laser.support.yaw_bridge","B14.laser.yoke.-1","B14.laser.yoke.1"},
    "25_entries_match_25_original_ids": set(planned) == set(original_25) and len(entries) == 25,
    "22_meshes_3_roots_17_unchanged": len(original_meshes) == 22 and len(original_roots) == 3 and changed.issubset(original_meshes) and len(original_meshes-changed) == 17 and manifest["unchanged_meshes"] == 17,
    "geometry_change_flags_exact": {id for id, r in planned.items() if r["geometry_change_proposed"]} == changed,
    "protected_1913_same_source": len(orig_manifest["protected_object_ids"]) == manifest["protected_non_target"] == 1913,
    "nine_optical_ids_same_B34": params["unchanged"]["body_ids"] == orig["body_ids"] and len(orig["body_ids"]) == 9,
    "roots_and_actions_same_B34": params["unchanged"]["world_yaw"] == orig["world_yaw"] and params["unchanged"]["pitch"] == orig["pitch"] and params["unchanged"]["body_delta_from_B24"] == orig["body_delta_from_B24"] and params["unchanged"]["shaft_delta_from_B24"] == orig["shaft_delta_from_B24"],
    "original_seat_constraints_same_B34": params["unchanged"]["fixed_seat_footprint"] == orig["fixed_seat"]["footprint"] and params["unchanged"]["fixed_seat_bottom_gap"] == orig["fixed_seat"]["bottom_gap"] and params["unchanged"]["fixed_seat_floor_upper_minimum"] == orig["fixed_seat"]["floor_upper_minimum"] and params["unchanged"]["fixed_seat_max_allowed_vertical_solid_thickness"] == orig["fixed_seat"]["max_allowed_vertical_solid_thickness"],
    "original_bearing_inlay_yoke_foot_same_B34": params["unchanged"]["bearing"] == orig["bearing"] and params["unchanged"]["inlay"] == orig["inlay"] and params["unchanged"]["yoke_x_intervals"] == orig["yokes"]["x_intervals"] and params["unchanged"]["yoke_contact_patches"] == orig["yokes"]["contact_patches"],
    "original_B34_seat_exact": all(params["old_B34_seat"][k] == orig["fixed_seat"][k] for k in params["old_B34_seat"]),
    "original_ten_licenses_exact": len(source["licenses"]) == 10 and e["original_licenses"] == source["licenses"],
    "invalid_95_indices_exact": len(invalid) == e["invalidated_count"] == c["affected_count"] == 95 and [r["source_index_0based"] for r in invalid] == expected_indices,
    "invalid_95_rows_match_C2214": invalid == c["affected_rows"],
    "invalid_95_rows_match_original_pair_details": all(r["pair"] == old_pairs[r["source_index_0based"]]["pair"] and r["old_kind"] == old_pairs[r["source_index_0based"]]["kind"] and r["old_region"] == old_pairs[r["source_index_0based"]].get("region") for r in invalid),
    "conditional_136_exact_complement": len(conditional) == e["conditional_count"] == c["unaffected_count_conditional_on_full_identity"] == 136 and [r["source_index_0based"] for r in conditional] == [i for i in range(231) if i not in set(expected_indices)] and all(r["pair"] == old_pairs[r["source_index_0based"]]["pair"] for r in conditional),
    "B43_all_73_rows_preserved_actual_expected": len(old_rows) == len(targets["old_B43_rows"]) == 73 and old_rows == targets["old_B43_rows"],
    "old_1pct_55pct_retained": params["unchanged"]["interface_area_tolerance_fraction"] == orig["interfaces"]["area_tolerance_fraction"] == 0.01 and params["unchanged"]["foundation_partial_contact_fraction_min"] == orig["interfaces"]["foundation_partial_contact_fraction_min"] == 0.55,
}
result = {"scope": "document identities and row equality only; no proposed geometry evaluated", "counts": {"bound_files": len(fixed["files"]), "bound_inputs": len(fixed["inputs"]), "owned": len(original_25), "meshes": len(original_meshes), "roots": len(original_roots), "protected": len(orig_manifest["protected_object_ids"]), "old_pair_proofs": len(old_pairs), "invalidated": len(invalid), "conditional": len(conditional), "original_licenses": len(source["licenses"]), "original_interface_rows": len(old_rows)}, "checks": checks, "binding_mismatches": [r for r in bind if not r["match"]]}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
print(json.dumps({"counts":result["counts"],"checks":checks,"binding_mismatches":result["binding_mismatches"]},ensure_ascii=False,indent=2))
assert all(checks.values()), "static binding/identity audit failed"
