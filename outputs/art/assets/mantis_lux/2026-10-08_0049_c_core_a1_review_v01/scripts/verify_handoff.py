"""Verify frozen CORE a1 failure evidence; no Blender execution."""

import hashlib
import json
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
OWN = Path(__file__).resolve().parents[1]
B_RUN = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18"
handoff_path = B_RUN / "data/a1_fixed_failure.json"
handoff = json.loads(handoff_path.read_text())


def check(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return {"path": str(path.relative_to(ROOT)), "expected": expected, "actual": actual, "matches": actual == expected}


checks = [check(B_RUN / relative, digest) for relative, digest in handoff["files"].items()]
checks += [
    check(ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/workfiles/candidate_r3.blend", "a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749"),
    check(ROOT / "outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/models/checkpoints/mantis_lux_exterior_v06.blend", "a052ad3da2686bdf2bef557c763c5b9e51bb593930d994c2012a626cbda4988a"),
    check(ROOT / "outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/reports/LOCAL_CORE_CONTACT_SAMPLE.md", "2adfc9f9c8705bc17e54344c4a91e10c7e65a5cedda4d47fa1834c8eff92e385"),
    check(ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2141_core_design_v10/renders/concept/energy_core_proposal.png", "d805cce9abfe56a79fef8bc80a1b9ba8486ffe2f8e179403312b45222f73941d"),
]
result = {
    "handoff_path": str(handoff_path.relative_to(ROOT)),
    "handoff_sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest(),
    "candidate_sha256": handoff["files"]["workfiles/core_contact_a1.blend"],
    "checked_count": len(checks),
    "mismatches": [x for x in checks if not x["matches"]],
    "all_match": all(x["matches"] for x in checks),
    "checks": checks,
}
(OWN / "data/handoff_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: result[key] for key in ("handoff_sha256", "candidate_sha256", "checked_count", "mismatches", "all_match")}, ensure_ascii=False, indent=2))
if not result["all_match"]:
    raise SystemExit(1)
