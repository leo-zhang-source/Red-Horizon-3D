#!/usr/bin/env python3
"""Bind the six already viewed planning/concept/original-light PNGs to the B51 packet."""

import hashlib
import json
import struct
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B51 = "outputs/art/assets/mantis_lux/2026-10-08_2157_main_support_revision_proposal_v51/"
B50 = "outputs/art/assets/mantis_lux/2026-10-08_2124_main_visual_diagnostic_v50/"
V09 = "outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/"
handoff = json.loads((ROOT / B51 / "data/fixed_handoff.json").read_text())
frozen = {row["path"]: row["sha256"] for row in handoff["files"] + handoff["inputs"]}
paths = [B51 + "renders/preview/side_plan.png", B51 + "renders/preview/low_aft_plan.png",
         B50 + "renders/preview/main_side.png", B50 + "renders/preview/low_aft.png",
         B50 + "renders/preview/context.png", V09 + "renders/concept/exterior_proposal.png"]
rows = []
for rel in paths:
    path = ROOT / rel
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    assert digest == frozen[rel], rel
    assert content[:8] == b"\x89PNG\r\n\x1a\n", rel
    dims = struct.unpack(">II", content[16:24])
    rows.append({"path": rel, "sha256": digest, "pixels": dims, "opened_and_viewed_by_C": True})
result = {"status": "six_viewed_images_match_B51_fixed_packet", "images": rows,
          "observation": "B51 line plans show thicker annulus and yoke roots but still a triangular seat in side view; original-light B50 shows prior thin disk and bright wedge. Only A judges design success.",
          "limit": "Viewing images and reading metadata does not establish 3D contact, visibility after construction, or actual new model shape."}
(RUN / "data/visual_receipt.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"status": result["status"], "count": len(rows)}, sort_keys=True))
