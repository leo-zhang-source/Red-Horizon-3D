"""C-only read-only re-extraction: same B42 Euler poses, protected matrices and restore."""
from pathlib import Path
import hashlib
import json
import math
import struct
import sys
import time
import traceback

sys.dont_write_bytecode = True
import bpy

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"
sys.path.insert(0, str(B38 / "scripts"))
from scene_records import snapshot

def read(path):
    return json.loads(path.read_text())

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def write(name, value):
    with (RUN / "data" / name).open("x") as f:
        json.dump(value, f, sort_keys=True, separators=(",", ":"), allow_nan=False)

def matrix(o, dg):
    return tuple(float(x) for row in o.evaluated_get(dg).matrix_world for x in row)

def matrix_digest(ids, dg):
    h = hashlib.sha256()
    data = {}
    for name in ids:
        values = matrix(bpy.data.objects[name], dg)
        data[name] = values
        encoded = name.encode("utf-8")
        h.update(struct.pack("<I", len(encoded)))
        h.update(encoded)
        h.update(struct.pack("<16d", *values))
    return h.hexdigest(), data

def candidate_geometry(o, dg):
    e = o.evaluated_get(dg)
    mesh = e.to_mesh()
    try:
        mesh.calc_loop_triangles()
        return {"local_vertices": [list(v.co) for v in mesh.vertices],
                "world_vertices": [list(e.matrix_world @ v.co) for v in mesh.vertices],
                "triangles": [list(t.vertices) for t in mesh.loop_triangles]}
    finally:
        e.to_mesh_clear()

started = time.monotonic()
candidate = B38 / "workfiles/main_mount_correction2.blend"
expected_candidate_sha = "fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a"
old_pose_grid = read(B38 / "data/actual_pose_matrices_r3.json")
pose_index = read(B42 / "data/pose_index.json")
manifest_path = ROOT / read(B38 / "data/dispatch.json")["module_manifest"]["path"]
manifest = read(manifest_path)
protected_ids = sorted(manifest["protected_non_target_ids"])
owned = manifest["roots"] + manifest["support_geometry_ids"] + manifest["body_rigid_only_ids"]
assert len(protected_ids) == 1913 and len(owned) == 25 and len(pose_index) == 117
assert digest(B42 / "data/fixed_handoff.json") == "fbefda77e05e6c5eb3ca8d13dedcc5f19411355b9bc02044679bca51109537fa"
assert digest(candidate) == expected_candidate_sha
assert Path(bpy.data.filepath).resolve() == candidate.resolve()
assert not (RUN / "data/protection_started.json").exists(), "C supplement is single execution"
write("protection_started.json", {"candidate_sha256": expected_candidate_sha, "method": "same B42 local XYZ Euler", "time": time.time()})

yaw = bpy.data.objects["B14.laser.yaw"]
pitch = bpy.data.objects["B14.laser.pitch"]
original_yaw = tuple(yaw.rotation_euler)
original_pitch = tuple(pitch.rotation_euler)
pre = None
post = None
neutral_sha = None
pose_rows = []
errors = []
try:
    assert yaw.rotation_mode == pitch.rotation_mode == "XYZ"
    assert original_yaw == original_pitch == (0.0, 0.0, 0.0)
    pre = snapshot()
    write("neutral_full_snapshot.json", pre)
    assert pre == read(B38 / "data/reopened_snapshot_r3.json"), "Neutral scene differs from B38 R3"
    dg = bpy.context.evaluated_depsgraph_get()
    neutral_sha, neutral_protected = matrix_digest(protected_ids, dg)
    write("neutral_protected_matrices.json", neutral_protected)
    for i, entry in enumerate(pose_index):
        assert entry["index"] == i
        assert (entry["yaw"], entry["pitch"]) == (old_pose_grid[i]["yaw"], old_pose_grid[i]["pitch"])
        assert digest(ROOT / entry["path"]) == entry["sha256"]
        yaw.rotation_euler = (0.0, 0.0, math.radians(entry["yaw"]))
        pitch.rotation_euler = (math.radians(-entry["pitch"]), 0.0, 0.0)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose_sha, protected_values = matrix_digest(protected_ids, dg)
        different = [n for n in protected_ids if protected_values[n] != neutral_protected[n]]
        frozen = read(ROOT / entry["path"])["objects"]
        owned_matrix_differences = []
        owned_geometry_differences = []
        for n in owned:
            o = bpy.data.objects[n]
            observed = [list(row) for row in o.evaluated_get(dg).matrix_world]
            if observed != frozen[n]["evaluated_matrix"]:
                owned_matrix_differences.append(n)
            if o.type == "MESH":
                g = candidate_geometry(o, dg)
                if any(g[k] != frozen[n][k] for k in ["local_vertices", "world_vertices", "triangles"]):
                    owned_geometry_differences.append(n)
        row = {"index": i, "yaw": entry["yaw"], "pitch": entry["pitch"],
               "protected_matrix_sha256": pose_sha,
               "same_protected_digest_as_neutral": pose_sha == neutral_sha,
               "protected_difference_count": len(different),
               "protected_difference_ids": different,
               "owned_matrix_difference_ids": owned_matrix_differences,
               "owned_geometry_difference_ids": owned_geometry_differences}
        pose_rows.append(row)
        if different or owned_matrix_differences or owned_geometry_differences:
            errors.append(row)
            break
except Exception as exc:
    errors.append({"exception": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()})
finally:
    yaw.rotation_euler = original_yaw
    pitch.rotation_euler = original_pitch
    bpy.context.view_layer.update()
    post = snapshot()
    write("restored_full_snapshot.json", post)
    write("protected_pose_digests.json", {"encoding": "sorted UTF-8 ID with little-endian uint32 byte length, followed by 16 little-endian binary64 row-major matrix entries",
                                          "neutral_sha256": neutral_sha, "protected_ids": protected_ids, "poses": pose_rows})
    diff_objects = sorted(n for n in pre["objects"] if pre["objects"][n] != post["objects"].get(n)) if pre else None
    write("independent_restoration.json", {"snapshot_equal": pre == post if pre else None,
                                           "changed_objects": diff_objects,
                                           "root_euler_restored": tuple(yaw.rotation_euler) == original_yaw and tuple(pitch.rotation_euler) == original_pitch,
                                           "candidate_sha256_after": digest(candidate),
                                           "candidate_same": digest(candidate) == expected_candidate_sha,
                                           "neutral_snapshot_sha256": digest(RUN / "data/neutral_full_snapshot.json") if pre else None,
                                           "restored_snapshot_sha256": digest(RUN / "data/restored_full_snapshot.json")})
    write("supplement_result.json", {"completed_poses": len(pose_rows), "errors": errors,
                                     "passed": not errors and len(pose_rows) == 117 and pre == post and digest(candidate) == expected_candidate_sha,
                                     "elapsed_seconds": time.monotonic() - started,
                                     "scope": "C read-only protected matrices and exact B42 pose reproducibility; no continuous/physical acceptance"})
    print(json.dumps({"completed_poses": len(pose_rows), "errors": len(errors), "snapshot_equal": pre == post,
                      "candidate_same": digest(candidate) == expected_candidate_sha}), flush=True)
if errors or len(pose_rows) != 117 or pre != post or digest(candidate) != expected_candidate_sha:
    raise RuntimeError("C protection supplement failed; no retry or model save")
