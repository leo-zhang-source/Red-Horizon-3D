"""Read-only independent frozen-reference and geometry inventory for B43 review."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data" / "inventory.json"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


packet_path = B43 / "data/fixed_handoff.json"
packet_sha = digest(packet_path)
packet = json.loads(packet_path.read_text())
bad = []
for group in ("files", "inputs"):
    for row in packet[group]:
        path = Path(row["path"])
        if not path.is_absolute():
            path = ROOT / path
        actual = digest(path) if path.is_file() else None
        if actual != row["sha256"]:
            bad.append({"group": group, "path": row["path"], "expected": row["sha256"], "actual": actual})

geometry = json.loads((B38 / "data/actual_geometry_r3.json").read_text())
current = geometry["candidate"]
restored = geometry["restored"]
manifest = json.loads((ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2011_main_physical_checks_plan_v24/data/module_manifest.json").read_text())
owned = set(manifest["owned_ids"])
external = {n: d for n, d in current.items() if n not in owned and d["type"] == "MESH"}
collision = sorted(set(external) & set(restored))
external.update({n: d for n, d in restored.items() if d["type"] == "MESH"})
index = json.loads((B42 / "data/pose_index.json").read_text())
pose_bad = []
pose_meshes = 0
pose_triangles = []
pose_ids = []
for i, row in enumerate(index):
    pose = json.loads((ROOT / row["path"]).read_text())
    objects = pose["objects"]
    if row["index"] != i or set(objects) != owned:
        pose_bad.append(i)
    m = [d for d in objects.values() if d["type"] == "MESH"]
    pose_meshes += len(m)
    pose_triangles.append(sum(len(d["triangles"]) for d in m))
    pose_ids.append([row["index"], row["yaw"], row["pitch"]])

result = {
    "handoff_sha256": packet_sha,
    "handoff_files": len(packet["files"]),
    "handoff_inputs": len(packet["inputs"]),
    "hash_mismatch": bad,
    "candidate_blend_sha256": digest(B38 / "workfiles/main_mount_correction2.blend"),
    "source_meshes": len(geometry["source_deck"]),
    "source_triangles": sum(len(d["triangles"]) for d in geometry["source_deck"].values()),
    "candidate_objects": len(current),
    "restored_objects": len(restored),
    "owned_objects": len(owned),
    "owned_meshes": sum(current[n]["type"] == "MESH" for n in owned),
    "external_name_collision": collision,
    "external_meshes": len(external),
    "external_triangles": sum(len(d["triangles"]) for d in external.values()),
    "pose_count": len(index),
    "pose_mesh_checks": pose_meshes,
    "pose_triangle_count_range": [min(pose_triangles), max(pose_triangles)],
    "pose_row_mismatch": pose_bad,
    "pose_ids": pose_ids,
}
OUT.write_text(json.dumps(result, indent=2))
print(json.dumps({k: v for k, v in result.items() if k != "pose_ids"}, indent=2))
assert packet_sha == "d2491a38d9019ecd4ea28d266700f2456d6139600d8e79991e0292179885336c"
assert not bad and not collision and not pose_bad
