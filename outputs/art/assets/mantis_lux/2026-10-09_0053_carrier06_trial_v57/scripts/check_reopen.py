"""Read-only actual Blender reopen and module structure check for P38/B57."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_utils import scene_snapshot

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
HERE = Path(__file__).resolve().parent.parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
candidate = HERE / "workfiles/carrier06_correction1.blend"
expected_candidate = "5d8cf2eb4ac3872e927a6e2437762a8efe3032258555d078fde61650aeda34a0"
assert sha(candidate) == expected_candidate
payload = json.loads((HERE / "data/module_mesh.json").read_text())
expected_scene = json.loads((HERE / "data/scene_after.json").read_text())
started = time.monotonic()
bpy.ops.wm.open_mainfile(filepath=str(candidate))
actual_scene = scene_snapshot()
assert actual_scene == expected_scene, "saved scene differs from pre-save snapshot"
target = bpy.data.objects["B16.core.contact.carrier.06"]
mesh = target.data
assert len(mesh.vertices) == payload["counts"]["vertices"]
assert len(mesh.polygons) == payload["counts"]["faces"]
assert all(max(abs(a - b) for a, b in zip(v.co, payload["vertices_world"][i])) < 1e-5
           for i, v in enumerate(mesh.vertices))
assert [list(poly.vertices) for poly in mesh.polygons] == payload["faces"]
bm = bmesh.new()
bm.from_mesh(mesh)
bm.normal_update()
nonmanifold = [e.index for e in bm.edges if not e.is_manifold]
duplicate_faces = len(bm.faces) - len({tuple(sorted(v.index for v in f.verts)) for f in bm.faces})
signed_volume = bm.calc_volume(signed=True)
assert not nonmanifold and duplicate_faces == 0 and signed_volume > 0
bm.free()
assert sha(candidate) == expected_candidate
result = {"candidate_sha256": expected_candidate, "actual_reopen_scene_equals_pre_save": True,
          "objects": len(actual_scene["objects"]), "vertices": len(mesh.vertices),
          "polygons": len(mesh.polygons), "nonmanifold_edges": len(nonmanifold),
          "duplicate_faces": duplicate_faces, "signed_volume_m3": signed_volume,
          "candidate_bytes_unchanged": True, "status": "author_actual_reopen_structure_passed_pending_contact_pair_C_review",
          "seconds": time.monotonic() - started,
          "peak_rss_bytes_macos": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          "blender": bpy.app.version_string}
(HERE / "data/reopen_check.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
