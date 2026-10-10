"""Verify the fixed B_WEAPONS read-only diagnostic package without Blender."""

import hashlib
import json
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
OWN_RUN = Path(__file__).resolve().parents[1]
B_RUN = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2351_weapons_module_v15"
handoff_path = B_RUN / "data/fixed_handoff.json"
handoff = json.loads(handoff_path.read_text())


def inspect(path, expected):
    exists = path.is_file()
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if exists else None
    return {"path": str(path.relative_to(ROOT)), "exists": exists, "expected": expected, "actual": actual, "matches": actual == expected}


items = [inspect(ROOT / entry["path"], entry["sha256"]) for entry in (handoff["candidate"], handoff["baseline"], handoff["planning_contract"])]
items += [inspect(B_RUN / relative, expected) for relative, expected in handoff["files"].items()]
items.append(inspect(ROOT / "outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png", "ce2c7a286e6b48865e2d92f4d2d0e6179841c592fdca25572dc26ab85e7bff7a"))
result = {
    "handoff_path": str(handoff_path.relative_to(ROOT)),
    "handoff_sha256": hashlib.sha256(handoff_path.read_bytes()).hexdigest(),
    "candidate_sha256": handoff["candidate"]["sha256"],
    "checked_count": len(items),
    "mismatches": [item for item in items if not item["matches"]],
    "all_match": all(item["matches"] for item in items),
    "checked": items,
}
(OWN_RUN / "data/handoff_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: result[key] for key in ("handoff_sha256", "candidate_sha256", "checked_count", "mismatches", "all_match")}, ensure_ascii=False, indent=2))
if not result["all_match"]:
    raise SystemExit(1)
