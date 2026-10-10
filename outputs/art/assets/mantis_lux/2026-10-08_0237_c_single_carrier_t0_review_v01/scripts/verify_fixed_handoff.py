#!/usr/bin/env python3
"""Read-only byte check of the fixed P06 carrier t0 handoff."""

import hashlib
import json
from pathlib import Path


def project_root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


root = project_root()
source = root / "outputs/art/assets/mantis_lux/2026-10-08_0207_single_carrier_trial_v25"
out = Path(__file__).resolve().parents[1] / "data/handoff_check.json"
packet = json.loads((source / "data/fixed_handoff.json").read_text())
rows = []
for name, expected in packet["files"].items():
    path = source / name
    actual = sha(path) if path.is_file() else None
    rows.append({"path": str(path.relative_to(root)), "match": actual == expected, "actual_sha256": actual})
inputs = json.loads((source / "data/inputs.json").read_text())
input_rows = []
for name, item in inputs.items():
    if not isinstance(item, dict) or "path" not in item or "sha256" not in item:
        continue
    path = root / item["path"]
    actual = sha(path) if path.is_file() else None
    input_rows.append({"name": name, "path": item["path"], "match": actual == item["sha256"]})
result = {
    "fixed_handoff_sha256": sha(source / "data/fixed_handoff.json"),
    "candidate_sha256": sha(source / "workfiles/carrier05_t0.blend"),
    "listed_count": len(rows),
    "listed_matching": sum(row["match"] for row in rows),
    "input_count": len(input_rows),
    "input_matching": sum(row["match"] for row in input_rows),
    "listed_files": rows,
    "input_files": input_rows,
    "scope": "Byte integrity only; no Blender or visual acceptance",
}
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({key: result[key] for key in ("listed_count", "listed_matching", "input_count", "input_matching", "candidate_sha256")}, ensure_ascii=False))
raise SystemExit(0 if result["listed_count"] == result["listed_matching"] == 48 and result["input_count"] == result["input_matching"] and result["candidate_sha256"] == packet["candidate_sha256"] else 1)
