"""C read-only parent-to-interval coverage audit of frozen B34 numerical proof."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34"
C1806 = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_1806_c_low_mount_numeric_review_v01"
F = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json"
manifest = json.loads((B / "data/scene_manifest.json").read_text())
proposal = json.loads((B / "data/proposed_parameters.json").read_text())
cert = json.loads((B / "data/continuous_envelope.json").read_text())
actual = json.loads(F.read_text())
prior = C1806 / "reports/INDEPENDENT_REVIEW.md"
prior_audit = C1806 / "data/continuous_audit.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


rows = defaultdict(list)
for rec in cert["interval_records"]:
    rows[rec["part"]].append(rec)
owned = manifest["objects"]
fixed = {"B14.laser.fitted_plinth", "B14.laser.foundation", "B14.laser.bearing", "B14.laser.bearing_inlay"}
motion = {}
for name, group in rows.items():
    frozen_parent = owned[name]["source_parent"]
    extracted_parent = actual["current"][name]["parent"] if name in actual["current"] else None
    pitch_child = frozen_parent == "B14.laser.pitch"
    actual_pitch_pairs = sorted({tuple(r["pitch"]) for r in group})
    yaw_pairs = sorted({tuple(r["yaw"]) for r in group})
    expected_pitch_pairs = [(i * 2.5, (i + 1) * 2.5) for i in range(8)] if pitch_child else [(0, 0)]
    expected_rows = 10 * len(expected_pitch_pairs)
    motion[name] = {
        "manifest_parent": frozen_parent,
        "B31_extracted_parent": extracted_parent,
        "is_body_id": name in proposal["body_ids"],
        "inherited_pitch_required": pitch_child,
        "actual_rows": len(group),
        "expected_rows_for_5deg_yaw_2_5deg_pitch_grid": expected_rows,
        "actual_pitch_pairs": actual_pitch_pairs,
        "expected_pitch_pairs": expected_pitch_pairs,
        "yaw_pairs": yaw_pairs,
        "recorded_candidate_pairs": sum(r["broad_pairs"] for r in group),
        "recorded_uncertified_pairs": sum(r["uncertified_pairs"] for r in group),
        "missing_pitch_pairs": [p for p in expected_pitch_pairs if p not in actual_pitch_pairs],
    }

missing = {n: d for n, d in motion.items() if d["missing_pitch_pairs"]}
four = {f"B14.laser.{part}.{side}" for part in ("trunnion", "axle_cap") for side in ("-1", "1")}
counts = Counter(d["manifest_parent"] for d in motion.values())
checks = {
    "frozen_B34_packet_and_prior_C_report": sha(B / "data/fixed_handoff.json") == "01debf45c09374397ffac578dd502134dc5cf52fab4a5a0cf20927b55e625b4c" and sha(prior) == "47d292650012978a9367d70439bcb7a91bde70e3f438b506815fc7a77d03a2bd" and sha(prior_audit) == "7ad96d7ecbc6bf5c2c48b368ad29c59c956b168ff27eff4434dc82ff378463ff",
    "B31_actual_parent_matches_B34_manifest_for_moving": all(d["manifest_parent"] == d["B31_extracted_parent"] for d in motion.values() if d["B31_extracted_parent"] is not None),
    "25_owned_and_18_moving_rows": len(owned) == 25 and len(motion) == 18 and len(set(owned) - fixed - set(motion)) == 3,
    "13_pitch_descendants_9_body_plus_4_joints": sum(d["inherited_pitch_required"] for d in motion.values()) == 13 and len(proposal["body_ids"]) == 9 and {n for n,d in motion.items() if d["inherited_pitch_required"] and not d["is_body_id"]} == four,
    "exactly_four_pitch_descendants_missed": set(missing) == four and all(d["actual_rows"] == 10 and d["actual_pitch_pairs"] == [(0, 0)] and len(d["missing_pitch_pairs"]) == 8 for d in missing.values()),
    "other_motion_rows_cover_declared_grid": all(d["actual_rows"] == d["expected_rows_for_5deg_yaw_2_5deg_pitch_grid"] and len(d["yaw_pairs"]) == 10 for n,d in motion.items() if n not in four),
    "810_saved_vs_1090_expected_intervals": len(cert["interval_records"]) == 810 and sum(d["expected_rows_for_5deg_yaw_2_5deg_pitch_grid"] for d in motion.values()) == 1090 and sum(d["expected_rows_for_5deg_yaw_2_5deg_pitch_grid"] - d["actual_rows"] for d in motion.values()) == 280,
    "58809_only_saved_candidate_pairs": sum(d["recorded_candidate_pairs"] for d in motion.values()) == cert["candidate_triangle_pairs"] == 58809,
}
out = {"checks": checks, "passed": all(checks.values()), "parent_counts_of_18_moving_parts": dict(counts), "missing_pitch_parts": sorted(missing), "missing_interval_rows": 280, "saved_rows": 810, "full_grid_rows_if_same_numerical_scheme": 1090, "saved_candidate_pairs": 58809, "per_part": motion, "limit": "This is a coverage audit of frozen B34 records. It does not recalculate any missing collision intervals, inspect B38 model, or invalidate separately checked fixed-seat/contact/stern numbers."}
(RUN / "data/motion_coverage_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks, "missing_parts": out["missing_pitch_parts"]}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
