#!/usr/bin/env python3
"""Rehash all B49 fixed-handoff references after the one actual C run."""

import hashlib
import json
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
handoff_path = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2122_main_neutral_preflight_v49/data/fixed_handoff.json"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


expected_handoff = "6262cd61f724f3b7c9c7052761a5922561b7849573aa957d53e70894e2bcd399"
assert sha(handoff_path) == expected_handoff
handoff = json.loads(handoff_path.read_text())
counts, mismatch = {}, []
for group in ("files", "inputs", "runtime_inputs"):
    counts[group] = len(handoff[group])
    for row in handoff[group]:
        path = Path(row["path"])
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() or sha(path) != row["sha256"]:
            mismatch.append({"group": group, "path": row["path"]})
result = {"handoff_sha256": expected_handoff, "after_one_C_actual_run": True,
          "counts": counts, "total": sum(counts.values()), "mismatches": mismatch}
(RUN / "data/B49_packet_after_audit.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"counts": counts, "total": result["total"], "mismatch_count": len(mismatch)}, sort_keys=True))
if mismatch:
    raise RuntimeError("B49 fixed handoff changed after C run")
