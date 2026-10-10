#!/usr/bin/env python3
"""Read-only integrity check for the fixed B21 main-gun handoff."""

import hashlib
import json
from pathlib import Path


def root_from_here() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("Project AGENTS.md not found")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


root = root_from_here()
batch = root / "outputs/art/assets/mantis_lux/2026-10-08_0056_main_gun_seating_v21"
out = Path(__file__).resolve().parents[1] / "data/handoff_check.json"
handoff = json.loads((batch / "data/fixed_handoff.json").read_text())
expected = {
    **{str(batch.relative_to(root) / name): sha for name, sha in handoff["files"].items()},
    handoff["planning_contract"]["path"]: handoff["planning_contract"]["sha256"],
    "outputs/knowledge/blender_workflow/2026-10-08_0051_main_gun_boundary_v08/reports/DECISION.md": "1a1924329ac0f204c373560fa2b634d8770131479667ec976902868cfb432b6f",
    "outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png": "ce2c7a286e6b48865e2d92f4d2d0e6179841c592fdca25572dc26ab85e7bff7a",
}
rows = []
for name, sha in expected.items():
    path = root / name
    actual = digest(path) if path.is_file() else None
    rows.append({"path": name, "expected_sha256": sha, "actual_sha256": actual, "match": actual == sha})
result = {
    "source_handoff": str((batch / "data/fixed_handoff.json").relative_to(root)),
    "source_handoff_sha256": digest(batch / "data/fixed_handoff.json"),
    "checked": len(rows),
    "matching": sum(row["match"] for row in rows),
    "all_match": all(row["match"] for row in rows),
    "files": rows,
    "scope": "Byte integrity only; not Blender geometry or visual acceptance",
}
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: result[key] for key in ("checked", "matching", "all_match")}, ensure_ascii=False))
raise SystemExit(0 if result["all_match"] else 1)
