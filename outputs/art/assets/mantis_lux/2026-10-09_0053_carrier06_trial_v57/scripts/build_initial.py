"""Apply the single registered P38 carrier06 module candidate to a B36 copy."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_utils import scene_snapshot

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
HERE = Path(__file__).resolve().parent.parent
START = time.monotonic()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
source = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1741_core_checkpoint_sector06_probe_v36/models/checkpoints/core05_outer_context_stage_checkpoint.blend"
source_sha = "0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f"
payload_path = HERE / "data/module_mesh.json"
expected_payload_sha = "de645b19948eff541bff08e39e955f674f816359023d9d567db4fe4de74b218b"
assert sha(source) == source_sha
assert sha(payload_path) == expected_payload_sha
payload = json.loads(payload_path.read_text())
assert payload["source_checkpoint_sha256"] == source_sha
assert payload["counts"]["faces"] == len(payload["faces"])
candidate = HERE / "workfiles/carrier06_correction1.blend"
assert not candidate.exists(), "one corrected candidate, no overwrite"

bpy.ops.wm.open_mainfile(filepath=str(source))
before = scene_snapshot()
assert len(before["objects"]) == 1943
target = bpy.data.objects["B16.core.contact.carrier.06"]
assert target.type == "MESH" and target.data.users == 1
assert all(abs(target.matrix_world[i][j] - (1 if i == j else 0)) < 1e-8 for i in range(4) for j in range(4))
materials = [m for m in target.data.materials]
old_polygon_materials = {p.material_index for p in target.data.polygons}
assert old_polygon_materials == {0} and len(materials) == 1
mesh = target.data
mesh.clear_geometry()
mesh.from_pydata([Vector(v) for v in payload["vertices_world"]], [], payload["faces"])
mesh.update(calc_edges=True)
assert len(mesh.vertices) == payload["counts"]["vertices"]
assert len(mesh.polygons) == payload["counts"]["faces"]
assert [m for m in mesh.materials] == materials
for polygon in mesh.polygons:
    polygon.material_index = 0
    polygon.use_smooth = False
bpy.context.view_layer.update()
after = scene_snapshot()
changed = sorted(n for n in before["objects"] if before["objects"][n] != after["objects"][n])
assert changed == [target.name], changed
assert set(before["objects"]) == set(after["objects"])
assert before["materials"] == after["materials"] and before["worlds"] == after["worlds"]
assert before["datablock_counts"] == after["datablock_counts"]
assert sha(source) == source_sha
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
assert sha(source) == source_sha

for name, snapshot in (("scene_before", before), ("scene_after", after)):
    (HERE / "data" / (name + ".json")).write_text(json.dumps(snapshot, separators=(",", ":")) + "\n")
result = {
    "assignment": "P38_CORE06_MODULE",
    "candidate": str(candidate.relative_to(ROOT)),
    "candidate_sha256": sha(candidate),
    "payload_sha256": expected_payload_sha,
    "changed_objects": changed,
    "non_target_object_count": 1942,
    "scene_materials_worlds_preserved": True,
    "initial_attempt_used": 1,
    "local_corrections_used": 1,
    "blender": bpy.app.version_string,
    "executable": bpy.app.binary_path,
    "elapsed_seconds": time.monotonic() - START,
    "peak_rss_bytes_macos": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    "status": "built_pending_reopen_visual_and_independent_review",
}
(HERE / "data/build_result.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
