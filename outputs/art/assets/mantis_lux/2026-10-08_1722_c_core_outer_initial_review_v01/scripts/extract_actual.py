"""C read-only Blender extraction of frozen P13 source and B32 saved candidate.

This script opens both .blend files, records actual mesh and scene values, and
never changes or saves either model. Run only after P registers its exact argv.
"""

import hashlib
import json
import time
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


RUN = Path(__file__).resolve().parent.parent
ROOT = next(parent for parent in RUN.parents if (parent / "AGENTS.md").is_file())
STATE = json.loads((RUN / "data/state.json").read_text())
SOURCE = ROOT / STATE["source"]["path"]
CANDIDATE = ROOT / STATE["candidate"]["path"]
TARGETS = ("B14.core.base.05", "B16.core.contact.outer.1")
REQUIRED_INTERFACES = ("B14.core.base.04", "B14.core.brace.0", "B14.core.brace.inset.0", "B16.core.contact.carrier.05", "B16.core.band_backing.05", "hull.upper")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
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


def data_item(item):
    for key in ("value", "vector", "color", "uv"):
        if hasattr(item, key):
            return simple(getattr(item, key))
    return {prop.identifier: simple(getattr(item, prop.identifier)) for prop in item.bl_rna.properties if prop.identifier != "rna_type" and not prop.is_readonly}


def mesh_record(mesh):
    return {
        "vertices": [list(v.co) for v in mesh.vertices],
        "edges": [list(e.vertices) for e in mesh.edges],
        "polygons": [{"vertices": list(p.vertices), "material": p.material_index, "smooth": p.use_smooth} for p in mesh.polygons],
        "materials": [m.name if m else None for m in mesh.materials],
        "attributes": {a.name: {"domain": a.domain, "type": a.data_type, "values": [data_item(v) for v in a.data]} for a in mesh.attributes},
        "uv_layers": {layer.name: [list(loop.uv) for loop in layer.data] for layer in mesh.uv_layers},
        "color_layers": {layer.name: {"domain": layer.domain, "type": layer.data_type, "values": [data_item(v) for v in layer.data]} for layer in mesh.color_attributes},
        "mesh_properties": {k: simple(v) for k, v in mesh.items()},
        "custom_normals": bool(getattr(mesh, "has_custom_normals", False)),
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


def object_record(obj, with_mesh):
    record = {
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
        "custom_properties": {k: simple(v) for k, v in obj.items()},
        "constraints": [(c.name, c.type, c.influence, c.mute) for c in obj.constraints],
        "modifiers": [modifier_record(m) for m in obj.modifiers],
    }
    if obj.type == "MESH":
        record["materials"] = [m.name if m else None for m in obj.data.materials]
        if with_mesh:
            record["mesh"] = mesh_record(obj.data)
    elif obj.type == "LIGHT":
        record["light"] = [obj.data.type, obj.data.energy, list(obj.data.color), {k: simple(v) for k, v in obj.data.items()}]
    elif obj.type == "CAMERA":
        record["camera"] = [obj.data.type, obj.data.lens, obj.data.clip_start, obj.data.clip_end, {k: simple(v) for k, v in obj.data.items()}]
    return record


def node_tree_record(owner):
    if not getattr(owner, "use_nodes", False) or owner.node_tree is None:
        return None
    tree = owner.node_tree
    nodes = []
    for node in tree.nodes:
        sockets = [(socket.name, simple(socket.default_value)) for socket in node.inputs if hasattr(socket, "default_value")]
        nodes.append((node.name, node.bl_idname, node.mute, sockets))
    links = sorted((link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name) for link in tree.links)
    return {"nodes": nodes, "links": links}


def scene_snapshot():
    objects = {}
    target_properties = {}
    for obj in bpy.data.objects:
        if obj.name in TARGETS:
            target_properties[obj.name] = object_record(obj, False)
        else:
            record = object_record(obj, True)
            objects[obj.name] = hashlib.sha256(json.dumps(record, sort_keys=True, default=str).encode()).hexdigest()
    materials = {m.name: {"diffuse": list(m.diffuse_color), "props": {k: simple(v) for k, v in m.items()}, "nodes": node_tree_record(m)} for m in bpy.data.materials}
    worlds = {w.name: {"color": list(w.color), "props": {k: simple(v) for k, v in w.items()}, "nodes": node_tree_record(w)} for w in bpy.data.worlds}
    scene = bpy.context.scene
    settings = {"world": scene.world.name if scene.world else None, "camera": scene.camera.name if scene.camera else None, "engine": scene.render.engine, "resolution": [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage], "view_transform": scene.view_settings.view_transform, "look": scene.view_settings.look, "exposure": scene.view_settings.exposure, "gamma": scene.view_settings.gamma}
    return {"objects": objects, "target_properties": target_properties, "materials": materials, "worlds": worlds, "scene_settings": settings,
            "counts": {"objects": len(bpy.data.objects), "meshes": len(bpy.data.meshes), "materials": len(bpy.data.materials), "worlds": len(bpy.data.worlds), "cameras": len(bpy.data.cameras), "lights": len(bpy.data.lights), "collections": len(bpy.data.collections)}}


def evaluated_triangles(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(depsgraph)
    mesh = e.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    try:
        mesh.calc_loop_triangles()
        vertices = [list(e.matrix_world @ v.co) for v in mesh.vertices]
        triangles = [{"vertices": list(t.vertices), "polygon": t.polygon_index, "material": mesh.polygons[t.polygon_index].material_index} for t in mesh.loop_triangles]
        return {"object": obj.name, "vertices": vertices, "triangles": triangles, "polygon_count": len(mesh.polygons), "world_matrix": [list(row) for row in obj.matrix_world]}
    finally:
        e.to_mesh_clear()


def evaluated_scene_bounds():
    """Enumerate every evaluated mesh, independent of B's near-neighbor list."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    boxes = {}
    triangle_count = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        e = obj.evaluated_get(depsgraph)
        mesh = e.to_mesh()
        try:
            mesh.calc_loop_triangles()
            triangle_count += len(mesh.loop_triangles)
            if not mesh.vertices:
                boxes[obj.name] = None
                continue
            coordinates = [e.matrix_world @ v.co for v in mesh.vertices]
            boxes[obj.name] = [[min(v[i] for v in coordinates) for i in range(3)], [max(v[i] for v in coordinates) for i in range(3)]]
        finally:
            e.to_mesh_clear()
    return boxes, triangle_count


def bounds_overlap(a, b):
    return a is not None and b is not None and all(a[0][axis] <= b[1][axis] + 1e-6 and b[0][axis] <= a[1][axis] + 1e-6 for axis in range(3))


def world_tree(record):
    return BVHTree.FromPolygons([Vector(v) for v in record["vertices"]], [tri["vertices"] for tri in record["triangles"]], all_triangles=True)


def cast(tree, origin, direction, distance):
    hit, normal, index, traveled = tree.ray_cast(Vector(origin), Vector(direction), distance)
    return {"triangle": index if hit is not None else None, "point": list(hit) if hit is not None else None, "normal": list(normal) if hit is not None else None, "distance": traveled if hit is not None else None}


started = time.monotonic()
source_hash = sha(SOURCE)
candidate_hash = sha(CANDIDATE)
assert source_hash == STATE["source"]["sha256"] and candidate_hash == STATE["candidate"]["sha256"]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
source_snapshot = scene_snapshot()
source_targets = {name: {"raw": mesh_record(bpy.data.objects[name].data), "evaluated": evaluated_triangles(bpy.data.objects[name])} for name in TARGETS}
source_bounds, source_scene_triangles = evaluated_scene_bounds()
bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
candidate_snapshot = scene_snapshot()
candidate_targets = {name: {"raw": mesh_record(bpy.data.objects[name].data), "evaluated": evaluated_triangles(bpy.data.objects[name])} for name in TARGETS}
candidate_bounds, scene_triangles = evaluated_scene_bounds()
target_boxes = [boxes[name] for boxes in (source_bounds, candidate_bounds) for name in TARGETS]
broad_phase_neighbors = sorted(name for name in set(source_bounds) | set(candidate_bounds) if name not in TARGETS and any(bounds_overlap(boxes.get(name), target_box) for boxes in (source_bounds, candidate_bounds) for target_box in target_boxes))
neighbor_names = sorted(set(broad_phase_neighbors) | set(REQUIRED_INTERFACES))
neighbors = {name: evaluated_triangles(bpy.data.objects[name]) for name in neighbor_names}

carrier = neighbors["B16.core.contact.carrier.05"]
base_tree = world_tree(candidate_targets["B14.core.base.05"]["evaluated"])
backing_tree = world_tree(neighbors["B16.core.band_backing.05"])
rays = {"lower": [], "top": []}
for tri_index, tri in enumerate(carrier["triangles"]):
    xyz = [Vector(carrier["vertices"][i]) for i in tri["vertices"]]
    nz = (xyz[1] - xyz[0]).cross(xyz[2] - xyz[0]).z
    top = all(abs(p.z - 239.0) <= 0.0001 for p in xyz) and nz > 0
    lower = nz < -1e-7 and max(p.z for p in xyz) < 238.9999
    if not (top or lower):
        continue
    for a in range(7):
        for b in range(7 - a):
            c = 6 - a - b
            point = (a * xyz[0] + b * xyz[1] + c * xyz[2]) / 6
            row = {"triangle": tri_index, "weights": [a, b, c], "point": list(point)}
            if lower:
                row["down"] = cast(base_tree, (point.x, point.y, point.z + 0.1), (0, 0, -1), 0.2)
                row["up"] = cast(base_tree, (point.x, point.y, point.z - 0.1), (0, 0, 1), 0.2)
                rays["lower"].append(row)
            else:
                row["up"] = cast(backing_tree, (point.x, point.y, point.z), (0, 0, 1), 0.2)
                rays["top"].append(row)

changed_non_targets = sorted(name for name in set(source_snapshot["objects"]) | set(candidate_snapshot["objects"]) if source_snapshot["objects"].get(name) != candidate_snapshot["objects"].get(name))
result = {
    "scope": "C read-only actual source/candidate Blender reopen; no model write or render",
    "source_sha256_before": source_hash,
    "candidate_sha256_before": candidate_hash,
    "source_sha256_after": sha(SOURCE),
    "candidate_sha256_after": sha(CANDIDATE),
    "blender_version": bpy.app.version_string,
    "blender_executable": bpy.app.binary_path,
    "render_engine": bpy.context.scene.render.engine,
    "source_snapshot": source_snapshot,
    "candidate_snapshot": candidate_snapshot,
    "non_target_count": len(source_snapshot["objects"]),
    "changed_non_targets": changed_non_targets,
    "source_targets": source_targets,
    "candidate_targets": candidate_targets,
    "source_evaluated_bounds": source_bounds,
    "candidate_evaluated_bounds": candidate_bounds,
    "source_scene_evaluated_triangles": source_scene_triangles,
    "broad_phase_neighbors": broad_phase_neighbors,
    "required_interfaces": REQUIRED_INTERFACES,
    "neighbors": neighbors,
    "carrier_ray_samples": rays,
    "candidate_scene_evaluated_triangles": scene_triangles,
    "elapsed_seconds": time.monotonic() - started,
}
(RUN / "data/actual_scene.json").write_text(json.dumps(result, ensure_ascii=False))
summary = {"source_objects": source_snapshot["counts"]["objects"], "candidate_objects": candidate_snapshot["counts"]["objects"], "non_target_count": result["non_target_count"], "changed_non_targets": len(changed_non_targets), "target_nonmesh_equal": source_snapshot["target_properties"] == candidate_snapshot["target_properties"], "source_mesh_bounds": len(source_bounds), "candidate_mesh_bounds": len(candidate_bounds), "broad_phase_neighbors": broad_phase_neighbors, "carrier_lower_samples": len(rays["lower"]), "carrier_top_samples": len(rays["top"]), "candidate_evaluated_triangles": scene_triangles, "seconds": result["elapsed_seconds"]}
print(json.dumps(summary))
assert result["source_sha256_after"] == source_hash and result["candidate_sha256_after"] == candidate_hash
assert not changed_non_targets and result["non_target_count"] == 1941
assert source_snapshot["target_properties"] == candidate_snapshot["target_properties"]
assert source_snapshot["materials"] == candidate_snapshot["materials"]
assert source_snapshot["worlds"] == candidate_snapshot["worlds"]
assert source_snapshot["scene_settings"] == candidate_snapshot["scene_settings"]
assert source_snapshot["counts"]["objects"] == candidate_snapshot["counts"]["objects"] == 1943
