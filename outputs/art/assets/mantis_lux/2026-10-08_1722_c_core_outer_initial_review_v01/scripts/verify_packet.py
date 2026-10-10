"""C read-only hash and existence check for B32's frozen handoff."""
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
HANDOFF = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0400_core_outer_local_repair_v32/data/fixed_handoff.json"
EXPECTED = "19485bca3f661f91708d46653ad6bce4cbc255e9e71d63be1a6e3e005ac517b0"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


packet = json.loads(HANDOFF.read_text())
digest = sha(HANDOFF)
assert digest == EXPECTED, digest
bad = []
for item in packet["files"]:
    path = ROOT / item["path"]
    if not path.is_file() or sha(path) != item["sha256"]:
        bad.append(item["path"])
assert len(packet["files"]) == 55 and not bad, bad
source = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0305_carrier_checkpoint_base_probe_v28/models/checkpoints/carrier05_context_technical_checkpoint.blend"
candidate = ROOT / packet["candidate"]
assert sha(source) == "ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4"
assert sha(candidate) == packet["candidate_sha256"] == "0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f"
result = {"handoff_sha256": digest, "listed_files": len(packet["files"]), "bad_files": bad, "source_sha256": sha(source), "candidate_sha256": sha(candidate), "accepted": packet["accepted"], "automatic_geometry_corrections": packet["automatic_geometry_corrections"]}
(RUN / "data/packet_check.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result))
