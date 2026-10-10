"""Freeze the P17/B36 read-only handoff after verifying its immutable inputs."""

import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
CHECKPOINT_SHA = "0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f"
CONTRACT_SHA = "03f30e298c3232c0a41fafff2854d992ca9eeb7f09ca4350d2c1f7646f783619"
CONTRACT = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_1741_core_checkpoint_sector06_plan_v17/reports/TASK_CONTRACT.md"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read(name):
    return json.loads((HERE / "data" / name).read_text())


assert sha(CONTRACT) == CONTRACT_SHA, "P17 contract changed"
inputs = read("inputs.json")
assert len(inputs) == 13
for entry in inputs:
    assert sha(ROOT / entry["path"]) == entry["sha256"], entry["path"]
checkpoint = HERE / "models/checkpoints/core05_outer_context_stage_checkpoint.blend"
assert sha(checkpoint) == CHECKPOINT_SHA
assert inputs[0]["sha256"] == CHECKPOINT_SHA
copy = read("checkpoint_copy.json")
assert copy["byte_identical"] is True and copy["blender_resave"] is False
assert sha(ROOT / copy["source"]["path"]) == sha(ROOT / copy["destination"]["path"]) == CHECKPOINT_SHA
registration = read("registration_extract.json")
assert sha(HERE / "scripts/extract_sector06.py") == "a5adada3ca3d89875ba727130a87e3fd45db2c679ae0e5775858ab7fc25e9a23"
assert registration, "registered extractor missing"
summary = read("extraction_summary.json")
assert summary["scene_objects"] == 1943
assert summary["scene_unchanged"] and summary["file_bytes_unchanged"] and summary["model_changes"] == 0
assert summary["source"]["sha256"] == CHECKPOINT_SHA
assert sha(HERE / "data/scene_before.json") == sha(HERE / "data/scene_after.json")
context = read("context_ids.json")
assert context["count"] == 1943 and len(context["objects"]) == 1943
stats = read("completed_scope_stats.json")
assert stats["source_face_count"] == 50 and stats["carrier_self_intersection_count"] == 10
assert stats["top_global_duplicate_area_m2"] > 0.008
assert stats["lower_global_duplicate_area_m2"] > 0.008
assert stats["near_layer_source"]["base06_to_actual_hull_below"]["certified"]
assert stats["near_layer_source"]["carrier06_to_actual_backing_above"]["certified"]
assert stats["model_changes"] == 0
pair = read("pair_audit06.json")
assert pair["all_possible_pairs"] == 6409313 and pair["model_changes"] == 0
visual = read("visual_review.json")
assert sha(ROOT / visual["image"]) == visual["sha256"]
assert visual["model_visual_acceptance"] is False
for name in ("SECTOR06_DIAGNOSIS.md", "NEXT_LOCAL_TASK.md", "CHECKPOINT_SCOPE.md"):
    assert (HERE / "reports" / name).is_file()

manifest = {}
for path in sorted(HERE.rglob("*")):
    if not path.is_file() or "__pycache__" in path.parts:
        continue
    relative = str(path.relative_to(HERE))
    if relative == "data/fixed_handoff.json" or (path.parent.name == "logs" and "freeze_packet" in path.name):
        continue
    manifest[relative] = sha(path)
packet = {
    "assignment": "P17_CORE_CHECKPOINT_SECTOR06_PROBE",
    "contract_sha256": CONTRACT_SHA,
    "checkpoint_sha256": CHECKPOINT_SHA,
    "input_count": len(inputs),
    "scene_objects": 1943,
    "model_changes": 0,
    "acceptance": "A1739 local stage scope only; C/P review of this diagnostic packet pending",
    "status": "fixed_readonly_handoff",
    "files_sha256": manifest,
    "excluded": ["data/fixed_handoff.json", "logs/*freeze_packet*.log", "scripts/__pycache__/"],
}
destination = HERE / "data/fixed_handoff.json"
destination.write_text(json.dumps(packet, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
print(json.dumps({"fixed_handoff_sha256": sha(destination), "file_count": len(manifest), "checkpoint_sha256": CHECKPOINT_SHA, "model_changes": 0}))
