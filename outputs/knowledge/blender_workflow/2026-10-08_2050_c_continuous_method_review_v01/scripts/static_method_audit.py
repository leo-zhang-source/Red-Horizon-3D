"""C read-only frozen B45 reference and 10-license identity audit."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data/static_method_audit.json"
B45 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2030_continuous_method_v45"
B38_SCOPE = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/internal_joint_scope.json"
B38_BLEND = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/workfiles/main_mount_correction2.blend"
C2029 = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2029_c_main_front3_independent_review_v01/reports/INDEPENDENT_FRONT3_REVIEW.md"


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


packet_file = B45 / "data/fixed_handoff_v2.json"
packet_sha = sha(packet_file)
packet = json.loads(packet_file.read_text())
bad = []
bound_paths = set()
for group in ("files", "inputs"):
    for ref in packet[group]:
        p = Path(ref["path"])
        if not p.is_absolute():
            p = ROOT / p
        bound_paths.add(p.resolve())
        actual = sha(p) if p.is_file() else None
        if actual != ref["sha256"]:
            bad.append({"group": group, "path": ref["path"], "expected": ref["sha256"], "actual": actual})

copy = json.loads((B45 / "data/frozen_joint_licenses.json").read_text())
old = json.loads(B38_SCOPE.read_text())
licenses = copy["licenses"]
reference_paths = {(ROOT / license["raw_reference"]["mesh_file"]).resolve() for license in licenses}
intervals = {}
for row in licenses:
    name = "/".join(row["pair"])
    intervals[name] = {"side": row["side"], "signed_x_interval": row["signed_x_interval"],
                       "raw_reference_object": row["raw_reference"]["object"],
                       "raw_reference_translation": row["raw_reference"]["translation"],
                       "frame_present": "frame" in row,
                       "exact_region_present": "exact_region" in row}

result = {
    "handoff_v2_sha256": packet_sha,
    "local_references": len(packet["files"]),
    "input_references": len(packet["inputs"]),
    "hash_mismatch": bad,
    "candidate_blend_sha256": sha(B38_BLEND),
    "C2029_report_sha256": sha(C2029),
    "license_copy_equal_original": licenses == old["licenses"],
    "original_scope_sha256": sha(B38_SCOPE),
    "licenses": len(licenses),
    "unique_pairs": len({tuple(x["pair"]) for x in licenses}),
    "side_counts": {str(side): sum(x["side"] == side for x in licenses) for side in (-1, 1)},
    "rows_with_explicit_frame_field": sum("frame" in x for x in licenses),
    "rows_without_explicit_frame_field": sum("frame" not in x for x in licenses),
    "signed_x_intervals": sorted({tuple(x["signed_x_interval"]) for x in licenses}),
    "all_reference_mesh_files_bound": all(p in bound_paths for p in reference_paths),
    "license_rows": intervals,
    "scope": "SHA and literal frozen-license identity only; no actual geometry/angle/volume computation",
}
OUT.write_text(json.dumps(result, indent=2))
print(json.dumps({k:v for k,v in result.items() if k != "license_rows"}, indent=2))
assert packet_sha == "9451daedffd62eff412763ca54584bb63f4e39344a45de7b0ae5e50df9b4c055"
assert len(packet["files"]) == 24 and len(packet["inputs"]) == 389 and not bad
assert result["candidate_blend_sha256"] == "fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a"
assert result["C2029_report_sha256"] == "05e9cd8692e595a53934941427a09df03584b4d6dab13bb8a610a5084b198a0e"
assert result["license_copy_equal_original"] and result["licenses"] == result["unique_pairs"] == 10
