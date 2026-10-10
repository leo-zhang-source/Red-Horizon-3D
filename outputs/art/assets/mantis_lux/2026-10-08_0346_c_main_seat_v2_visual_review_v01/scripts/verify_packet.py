#!/usr/bin/env python3
"""Read-only B24 fixed packet integrity check for C visual review."""
import hashlib
import json
from pathlib import Path

root = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
run = Path(__file__).resolve().parents[1]
b24 = root / "outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24"
fixed = json.loads((b24 / "data/fixed_handoff.json").read_text())


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


items = []
for item in fixed["files"]:
    p = root / item["path"]
    items.append({"path": item["path"], "match": p.is_file() and
                  sha(p) == item["sha256"] and p.stat().st_size == item["bytes"]})
candidate = b24 / "workfiles/main_seat_correction1.blend"
result = {
    "handoff_sha256": sha(b24 / "data/fixed_handoff.json"),
    "listed_files": len(items),
    "matching_files": sum(x["match"] for x in items),
    "failures": [x for x in items if not x["match"]],
    "candidate_sha256": sha(candidate),
    "candidate_matches_handoff": sha(candidate) == fixed["candidate_sha256"],
    "C_blender_reopened": False,
    "scope": "Packet integrity and visual review only; author numeric checks not C independent geometry acceptance",
}
(run / "data/packet_check.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(0 if result["listed_files"] == result["matching_files"]
                 and result["candidate_matches_handoff"] else 1)
