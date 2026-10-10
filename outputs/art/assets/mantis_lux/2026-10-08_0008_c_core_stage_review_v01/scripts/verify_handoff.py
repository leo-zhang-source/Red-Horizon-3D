"""Verify the fixed B_CORE diagnostic package without opening Blender."""

import hashlib
import json
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
OWN_RUN = Path(__file__).resolve().parents[1]
B_RUN = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2351_core_module_v16"
handoff_path = B_RUN / "data/diagnostic_handoff.json"
handoff = json.loads(handoff_path.read_text())
expected_handoff_sha = "c70762ebc0c11b6fd0a823a36b083b92cba9acf4607f25cdc2903c6a7a9614ae"


def check(path, expected):
    exists = path.is_file()
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if exists else None
    return {"path": str(path.relative_to(ROOT)), "exists": exists, "expected": expected, "actual": actual, "matches": actual == expected}


items = [check(handoff_path, expected_handoff_sha)]
items.append(check(ROOT / handoff["planning_contract"]["path"], handoff["planning_contract"]["sha256"]))
items.append(check(ROOT / handoff["fixed_candidate"]["path"], handoff["fixed_candidate"]["sha256"]))
for entry in handoff["source_refs_unchanged"]:
    items.append(check(ROOT / entry["path"], entry["sha256"]))
for relative, expected in handoff["files"].items():
    items.append(check(B_RUN / relative, expected))

result = {
    "handoff_sha256": expected_handoff_sha,
    "candidate_sha256": handoff["fixed_candidate"]["sha256"],
    "checked_count": len(items),
    "mismatches": [item for item in items if not item["matches"]],
    "all_match": all(item["matches"] for item in items),
    "checked": items,
}
(OWN_RUN / "data/handoff_check.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({key: result[key] for key in ("handoff_sha256", "candidate_sha256", "checked_count", "mismatches", "all_match")}, indent=2, ensure_ascii=False))
if not result["all_match"]:
    raise SystemExit(1)
