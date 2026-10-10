"""C read-only Blender reopening of frozen source and carrier t0 candidate.

This script extracts actual evaluated triangles and independently compares saved
scene records. It never edits or saves a .blend file.
"""

import hashlib
import json
import time
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "AGENTS.md").is_file())
RUN = Path(__file__).resolve().parents[1]
BATCH = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0207_single_carrier_trial_v25"
INPUTS = json.loads((BATCH / "data/inputs.json").read_text())
SOURCE = ROOT / INPUTS["candidate"]["path"]
CANDIDATE = BATCH / "workfiles/carrier05_t0.blend"
EXPECTED_SOURCE = "44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb"
EXPECTED_CANDIDATE = "ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4"
TARGET = "B16.core.contact.carrier.05"
BASE = "B14.core.base.05"
BACKING = "B16.core.band_backing.05"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def simple(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if hasattr(value, "to_list"):
        return list(value.to_list())
    if hasattr(value, "__iter__") and not isinstance(value, (dict, str)):
        try:
            return [simple(x) for x in value]
        except (TypeError, ValueError):
            pass
    if hasattr(value, "name"):
        return value.name
    return str(value)


def mesh_record(obj):
    mesh = obj.data
    return {
        "vertices": [list(v.co) for v in mesh.vertices],
        "polygons": [(list(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
        "edges": [list(e.vertices) for e in mesh.edges],
        "uv_layers": [(layer.name, [list(loop.uv) for loop in layer.data]) for layer in mesh.uv_layers],
        "color_layers": [(layer.name, layer.domain, layer.data_type, [simple(x.color) for x in layer.data]) for layer in mesh.color_attributes],
    }


def modifier_record(modifier):
    result = {"name": modifier.name, "type": modifier.type}
    for prop in modifier.bl_rna.properties:
        if prop.identifier in {"rna_type", "name", "type"} or prop.is_readonly:
            continue
        try:
            result[prop.identifier] = simple(getattr(modifier, prop.identifier))
        except (AttributeError, TypeError, ValueError):
            continue
    return result


def object_record(obj, include_mesh):
    result = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "parent_type": obj.parent_type,
        "matrix_world": [list(row) for row in obj.matrix_world],
        "matrix_basis": [list(row) for row in obj.matrix_basis],
        "matrix_parent_inverse": [list(row) for row in obj.matrix_parent_inverse],
        "hide_render": obj.hide_render,
        "hide_viewport": obj.hide_viewport,
        "hide_get": obj.hide_get(),
        "display_type": obj.display_type,
        "collections": sorted(c.name for c in obj.users_collection),
        "custom_properties": {key: simple(value) for key, value in obj.items()},
        "modifiers": [modifier_record(mod) for mod in obj.modifiers],
        "constraints": [(c.name, c.type, c.influence, c.mute) for c in obj.constraints],
    }
    if obj.type == "MESH":
        result["materials"] = [m.name if m else None for m in obj.data.materials]
        if include_mesh:
            result["mesh"] = mesh_record(obj)
    elif obj.type == "LIGHT":
        result["light"] = [obj.data.type, obj.data.energy, list(obj.data.color), obj.data.use_nodes]
    elif obj.type == "CAMERA":
        result["camera"] = [obj.data.type, obj.data.lens, obj.data.clip_start, obj.data.clip_end]
    return result


def node_tree_record(owner):
    if not getattr(owner, "use_nodes", False) or owner.node_tree is None:
        return None
    tree = owner.node_tree
    nodes = []
    for node in tree.nodes:
        inputs = []
        for socket in node.inputs:
            if hasattr(socket, "default_value"):
                inputs.append((socket.name, simple(socket.default_value)))
        nodes.append((node.name, node.bl_idname, node.mute, inputs))
    links = sorted((link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name) for link in tree.links)
    return {"nodes": nodes, "links": links}


def scene_snapshot():
    objects = {}
    target_properties = None
    for obj in bpy.data.objects:
        if obj.name == TARGET:
            target_properties = object_record(obj, False)
        else:
            record = object_record(obj, True)
            objects[obj.name] = hashlib.sha256(json.dumps(record, sort_keys=True, default=str).encode()).hexdigest()
    materials = {mat.name: {"diffuse": list(mat.diffuse_color), "props": {k: simple(v) for k, v in mat.items()}, "nodes": node_tree_record(mat)} for mat in bpy.data.materials}
    worlds = {world.name: {"color": list(world.color), "props": {k: simple(v) for k, v in world.items()}, "nodes": node_tree_record(world)} for world in bpy.data.worlds}
    return {"objects": objects, "target_properties": target_properties, "materials": materials, "worlds": worlds,
            "cameras": {obj.name: object_record(obj, False) for obj in bpy.data.objects if obj.type == "CAMERA"},
            "lights": {obj.name: object_record(obj, False) for obj in bpy.data.objects if obj.type == "LIGHT"},
            "counts": {"objects": len(bpy.data.objects), "materials": len(bpy.data.materials), "worlds": len(bpy.data.worlds), "cameras": len(bpy.data.cameras), "lights": len(bpy.data.lights)}}


def evaluated_triangles(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    try:
        mesh.calc_loop_triangles()
        verts = [list(evaluated.matrix_world @ v.co) for v in mesh.vertices]
        tris = [{"vertices": list(t.vertices), "polygon": t.polygon_index, "material_index": mesh.polygons[t.polygon_index].material_index}
                for t in mesh.loop_triangles]
        return {"object": obj.name, "world_matrix": [list(row) for row in obj.matrix_world], "vertices": verts, "triangles": tris,
                "polygons": len(mesh.polygons), "modifiers": [(m.name, m.type) for m in obj.modifiers]}
    finally:
        evaluated.to_mesh_clear()


started = time.monotonic()
before_source = sha(SOURCE)
before_candidate = sha(CANDIDATE)
assert before_source == EXPECTED_SOURCE and before_candidate == EXPECTED_CANDIDATE
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
source_snapshot = scene_snapshot()
bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
candidate_snapshot = scene_snapshot()
target = bpy.data.objects[TARGET]
actual = {"target": evaluated_triangles(target), "base": evaluated_triangles(bpy.data.objects[BASE]),
          "backing": evaluated_triangles(bpy.data.objects[BACKING])}


def world_tree(record):
    return BVHTree.FromPolygons([Vector(v) for v in record["vertices"]],
                                [tri["vertices"] for tri in record["triangles"]], all_triangles=True)


def cast(tree, origin, direction, distance):
    point, normal, index, traveled = tree.ray_cast(Vector(origin), Vector(direction), distance)
    return {"triangle": index if point is not None else None,
            "point": list(point) if point is not None else None,
            "normal": list(normal) if point is not None else None,
            "distance": traveled if point is not None else None}


base_tree = world_tree(actual["base"])
backing_tree = world_tree(actual["backing"])
depsgraph = bpy.context.evaluated_depsgraph_get()
evaluated_triangle_count = 0
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        evaluated_triangle_count += len(mesh.loop_triangles)
    finally:
        evaluated.to_mesh_clear()
rays = {"lower": [], "top": []}
vertices = actual["target"]["vertices"]
for tri_index, tri in enumerate(actual["target"]["triangles"]):
    xyz = [Vector(vertices[i]) for i in tri["vertices"]]
    nz = (xyz[1] - xyz[0]).cross(xyz[2] - xyz[0]).z
    is_top = all(abs(v.z - 239.0) <= 0.0001 for v in xyz) and nz > 0
    is_lower = nz < -1e-7 and max(v.z for v in xyz) < 238.9999
    if not (is_top or is_lower):
        continue
    for a in range(7):
        for b in range(7 - a):
            c = 6 - a - b
            p = (a * xyz[0] + b * xyz[1] + c * xyz[2]) / 6
            row = {"triangle": tri_index, "weights": [a, b, c], "point": list(p)}
            if is_lower:
                row["down"] = cast(base_tree, (p.x, p.y, p.z + 0.1), (0, 0, -1), 0.2)
                row["up"] = cast(base_tree, (p.x, p.y, p.z - 0.1), (0, 0, 1), 0.2)
                rays["lower"].append(row)
            else:
                row["up"] = cast(backing_tree, (p.x, p.y, p.z), (0, 0, 1), 0.2)
                rays["top"].append(row)
changed_non_targets = sorted(name for name in set(source_snapshot["objects"]) | set(candidate_snapshot["objects"])
                             if source_snapshot["objects"].get(name) != candidate_snapshot["objects"].get(name))
result = {
    "source_sha256_before": before_source,
    "candidate_sha256_before": before_candidate,
    "source_sha256_after": sha(SOURCE),
    "candidate_sha256_after": sha(CANDIDATE),
    "blender_version": bpy.app.version_string,
    "source_counts": source_snapshot["counts"],
    "candidate_counts": candidate_snapshot["counts"],
    "non_target_checked": len(source_snapshot["objects"]),
    "changed_non_targets": changed_non_targets,
    "target_non_mesh_properties_equal": source_snapshot["target_properties"] == candidate_snapshot["target_properties"],
    "materials_equal": source_snapshot["materials"] == candidate_snapshot["materials"],
    "worlds_equal": source_snapshot["worlds"] == candidate_snapshot["worlds"],
    "lights_equal": source_snapshot["lights"] == candidate_snapshot["lights"],
    "cameras_equal": source_snapshot["cameras"] == candidate_snapshot["cameras"],
    "geometry": actual,
    "evaluated_scene_triangles": evaluated_triangle_count,
    "ray_samples": rays,
    "seconds": time.monotonic() - started,
    "read_only": True,
}
out = RUN / "data/actual_scene.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
brief = {"objects": result["candidate_counts"]["objects"], "non_target_checked": result["non_target_checked"],
         "changed_non_targets": len(changed_non_targets), "target_properties_equal": result["target_non_mesh_properties_equal"],
         "actual_triangles": len(actual["target"]["triangles"]), "seconds": result["seconds"]}
print(json.dumps(brief, ensure_ascii=False))
assert not changed_non_targets and result["target_non_mesh_properties_equal"]
assert result["materials_equal"] and result["worlds_equal"] and result["lights_equal"] and result["cameras_equal"]
assert result["source_sha256_after"] == EXPECTED_SOURCE and result["candidate_sha256_after"] == EXPECTED_CANDIDATE
