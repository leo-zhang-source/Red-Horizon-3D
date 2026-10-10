"""Verify fixed B_SURFACE a4 files and source references without Blender."""

import hashlib
import json
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
OWN = Path(__file__).resolve().parents[1]
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20"
handoff_path = B / "data/fixed_handoff_r2.json"
handoff = json.loads(handoff_path.read_text())

def check(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return {"path": str(path.relative_to(ROOT)), "expected": expected, "actual": actual, "matches": actual == expected}

items = [check(B / x["path"], x["sha256"]) for x in handoff["files"]]
items += [check(ROOT / x["path"], x["sha256"]) for x in handoff["input_refs"]]
items.append(check(ROOT / handoff["candidate"]["path"], handoff["candidate"]["sha256"]))
items.append(check(ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17/renders/preview/repair_zone.png", "f2018db62c1a30a0c89517d0f1fc4f1fa8e3de96eb4daeb4c7ef0bdf5a48c528"))
a_decision = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_0133_shield_support_boundary_v09/reports/DECISION.md"
result = {
    "handoff_path": str(handoff_path.relative_to(ROOT)),
    "handoff_sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest(),
    "candidate_sha256": handoff["candidate"]["sha256"],
    "A_decision_path": str(a_decision.relative_to(ROOT)),
    "A_decision_sha256_observed": hashlib.sha256(a_decision.read_bytes()).hexdigest() if a_decision.is_file() else None,
    "checked_count": len(items),
    "mismatches": [x for x in items if not x["matches"]],
    "all_match": all(x["matches"] for x in items),
    "checked": items,
}
(OWN / "data/handoff_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({k: result[k] for k in ("handoff_sha256", "candidate_sha256", "A_decision_sha256_observed", "checked_count", "mismatches", "all_match")}, ensure_ascii=False, indent=2))
if not result["all_match"] or result["A_decision_sha256_observed"] is None:
    raise SystemExit(1)
