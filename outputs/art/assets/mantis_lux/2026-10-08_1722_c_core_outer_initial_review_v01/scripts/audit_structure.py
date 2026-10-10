"""C independent structural and scope audit of actual B28/B32 Blender extraction."""
import json
import math
from collections import Counter, defaultdict, deque
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
actual = json.loads((RUN / "data/actual_scene.json").read_text())
params = json.loads((ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0400_core_outer_local_repair_v32/data/parameters.json").read_text())
prior_c = json.loads((ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0336_c_carrier_outer_probe_review_v01/data/audit.json").read_text())
BASE = "B14.core.base.05"
SHOE = "B16.core.contact.outer.1"


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def face_key(raw, face):
    ordered = [tuple(raw["vertices"][i]) for i in face["vertices"]]
    rotations = [tuple(ordered[i:] + ordered[:i]) for i in range(len(ordered))]
    return (min(rotations), face["material"], face["smooth"])


def edge_key(a, b):
    return tuple(sorted((tuple(a), tuple(b))))


def region_boundary(raw, polygon_indices):
    counts = Counter()
    for i in polygon_indices:
        face = raw["polygons"][i]
        coords = [raw["vertices"][j] for j in face["vertices"]]
        for a, b in zip(coords, coords[1:] + coords[:1]):
            counts[edge_key(a, b)] += 1
    return {edge for edge, n in counts.items() if n == 1}, max(counts.values(), default=0)


def tri_xyz(geometry, tri):
    return [geometry["vertices"][j] for j in tri["vertices"]]


def triangle_normal(xyz):
    n = cross(sub(xyz[1], xyz[0]), sub(xyz[2], xyz[0]))
    magnitude = norm(n)
    return tuple(v / magnitude for v in n) if magnitude else None


def normal_variation(geometry, polygon_ids):
    selected = [(i, t) for i, t in enumerate(geometry["triangles"]) if t["polygon"] in polygon_ids]
    edge_uses = defaultdict(list)
    normals = {}
    for i, tri in selected:
        normals[i] = triangle_normal(tri_xyz(geometry, tri))
        ids = tri["vertices"]
        for a, b in zip(ids, ids[1:] + ids[:1]):
            edge_uses[tuple(sorted((a, b)))].append(i)
    angles = []
    for uses in edge_uses.values():
        if len(uses) == 2:
            n0, n1 = normals[uses[0]], normals[uses[1]]
            angles.append(math.degrees(math.acos(max(-1.0, min(1.0, dot(n0, n1))))))
    return {"triangles": len(selected), "internal_edges": len(angles), "max_angle_degrees": max(angles, default=None), "over_20_degrees": sum(v > 20 for v in angles)}


def topology(geometry):
    vertices = geometry["vertices"]
    triangles = geometry["triangles"]
    edges = defaultdict(list)
    graph = {i: set() for i in range(len(vertices))}
    areas = []
    face_ids = Counter()
    ref = vertices[0]
    volume = 0.0
    for tri in triangles:
        ids = tri["vertices"]
        xyz = [vertices[i] for i in ids]
        v1, v2 = sub(xyz[1], xyz[0]), sub(xyz[2], xyz[0])
        areas.append(norm(cross(v1, v2)) / 2)
        volume += dot(sub(xyz[0], ref), cross(sub(xyz[1], ref), sub(xyz[2], ref))) / 6
        face_ids[tuple(sorted(ids))] += 1
        for a, b in zip(ids, ids[1:] + ids[:1]):
            edges[tuple(sorted((a, b)))].append((a, b))
            graph[a].add(b)
            graph[b].add(a)
    pending = set(graph)
    components = []
    while pending:
        stack = [next(iter(pending))]
        seen = set()
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(graph[node] - seen)
        pending -= seen
        components.append(len(seen))
    return {"vertices": len(vertices), "triangles": len(triangles), "nonmanifold_edges": sum(len(v) != 2 for v in edges.values()), "orientation_errors": sum(len(v) == 2 and v[0] != v[1][::-1] for v in edges.values()), "degenerate_triangles": sum(area <= 1e-8 for area in areas), "duplicate_triangles": sum(n - 1 for n in face_ids.values() if n > 1), "components": components, "signed_volume_m3": volume}


def bounds_overlap(a, b):
    return a is not None and b is not None and all(a[0][k] <= b[1][k] + 1e-6 and b[0][k] <= a[1][k] + 1e-6 for k in range(3))


checks = {}
checks["source_candidate_bytes_unchanged"] = actual["source_sha256_before"] == actual["source_sha256_after"] and actual["candidate_sha256_before"] == actual["candidate_sha256_after"]
checks["1941_non_targets_exact"] = actual["non_target_count"] == 1941 and not actual["changed_non_targets"]
checks["target_nonmesh_exact"] = actual["source_snapshot"]["target_properties"] == actual["candidate_snapshot"]["target_properties"]
checks["presentation_exact"] = all(actual["source_snapshot"][key] == actual["candidate_snapshot"][key] for key in ("materials", "worlds", "scene_settings"))
checks["budget"] = actual["candidate_snapshot"]["counts"]["objects"] == 1943 and actual["candidate_scene_evaluated_triangles"] <= 400000

source_bounds = actual["source_evaluated_bounds"]
candidate_bounds = actual["candidate_evaluated_bounds"]
all_target_boxes = [bounds[name] for bounds in (source_bounds, candidate_bounds) for name in (BASE, SHOE)]
expected_neighbors = sorted(name for name in set(source_bounds) | set(candidate_bounds) if name not in (BASE, SHOE) and any(bounds_overlap(bounds.get(name), box) for bounds in (source_bounds, candidate_bounds) for box in all_target_boxes))
checks["all_actual_AABB_neighbors_extracted"] = expected_neighbors == actual["broad_phase_neighbors"] and set(expected_neighbors).issubset(actual["neighbors"])

old = actual["source_targets"][BASE]["raw"]
new = actual["candidate_targets"][BASE]["raw"]
removed_ids = set(params["base"]["removed_original_polygon_ids"])
protected_ids = set(params["base"]["protected_original_polygon_ids"])
assert len(removed_ids) == 72 and len(protected_ids) == 305 and removed_ids | protected_ids == set(range(len(old["polygons"])))
queues = defaultdict(deque)
for index, face in enumerate(new["polygons"]):
    queues[face_key(new, face)].append(index)
matched = {}
missing = []
for index in sorted(protected_ids):
    key = face_key(old, old["polygons"][index])
    if queues[key]:
        matched[index] = queues[key].popleft()
    else:
        missing.append(index)
new_face_indices = sorted(index for queue in queues.values() for index in queue)
checks["305_protected_base_polygons_exact"] = not missing and len(matched) == 305 and len(new_face_indices) == 32
inner_ids = set(prior_c["bands"]["t0"]["inner151_178"]["ids"])
checks["97_inner_and_61_carrier_source_preserved"] = len(inner_ids) == 97 and inner_ids.issubset(matched) and prior_c["accepted_source_61_subset_inner"] is True
source_counter = Counter(tuple(v) for v in old["vertices"])
removed_vertices = [tuple(old["vertices"][i]) for i in params["base"]["removed_unreferenced_outer_interior_vertex_ids"]]
for vertex in removed_vertices:
    source_counter[vertex] -= 1
candidate_counter = Counter(tuple(v) for v in new["vertices"])
checks["base_only_20_unused_vertices_removed"] = len(removed_vertices) == 20 and candidate_counter == +source_counter and len(new["vertices"]) == 190
old_boundary, old_max_incidence = region_boundary(old, removed_ids)
new_boundary, new_max_incidence = region_boundary(new, new_face_indices)
boundary_points = {p for edge in old_boundary for p in edge}
new_used_points = {tuple(new["vertices"][i]) for pid in new_face_indices for i in new["polygons"][pid]["vertices"]}
checks["outer_region_same_34_edges_no_new_points"] = len(old_boundary) == len(new_boundary) == 34 and old_boundary == new_boundary and new_used_points.issubset(boundary_points) and old_max_incidence <= 2 and new_max_incidence <= 2
new_outer = normal_variation(actual["candidate_targets"][BASE]["evaluated"], set(new_face_indices))
old_outer = normal_variation(actual["source_targets"][BASE]["evaluated"], removed_ids)
new_inner_ids = {matched[i] for i in inner_ids}
new_inner = normal_variation(actual["candidate_targets"][BASE]["evaluated"], new_inner_ids)
checks["outer_normal_target"] = new_outer["triangles"] == 32 and new_outer["max_angle_degrees"] <= 15 and new_outer["over_20_degrees"] == 0

old_shoe = actual["source_targets"][SHOE]["raw"]
new_shoe = actual["candidate_targets"][SHOE]["raw"]
shoe_xy_changes = [i for i, (a, b) in enumerate(zip(old_shoe["vertices"], new_shoe["vertices"])) if a[:2] != b[:2]]
shoe_upper_changes = [i for i in range(100, 200) if old_shoe["vertices"][i] != new_shoe["vertices"][i]]
shoe_lower_z_changes = [i for i in range(100) if old_shoe["vertices"][i][2] != new_shoe["vertices"][i][2]]
checks["shoe_XY_and_entire_top_exact"] = len(old_shoe["vertices"]) == len(new_shoe["vertices"]) == 200 and not shoe_xy_changes and not shoe_upper_changes
checks["shoe_topology_and_face_semantics_exact"] = old_shoe["edges"] == new_shoe["edges"] and old_shoe["polygons"] == new_shoe["polygons"] and old_shoe["materials"] == new_shoe["materials"]

attribute_results = {}
for name, a, b in ((BASE, old, new), (SHOE, old_shoe, new_shoe)):
    names_a, names_b = set(a["attributes"]), set(b["attributes"])
    extra = sorted(names_b - names_a)
    removed = sorted(names_a - names_b)
    layer = b["attributes"].get("material_index", {})
    direct_materials = [p["material"] for p in a["polygons"]], [p["material"] for p in b["polygons"]]
    other_flags = {key: {"source_values": sorted({str(v) for v in a["attributes"][key]["values"]}), "candidate_values": sorted({str(v) for v in b["attributes"][key]["values"]})} for key in (".select_vert", ".select_edge", ".select_poly", "sharp_face")}
    uniform_same = all(value["source_values"] == value["candidate_values"] for value in other_flags.values())
    ok = extra == ["material_index"] and not removed and layer.get("domain") == "FACE" and layer.get("type") == "INT" and set(layer.get("values", [])) == {0} and set(direct_materials[0]) == set(direct_materials[1]) == {0} and a["uv_layers"] == b["uv_layers"] and a["color_layers"] == b["color_layers"] and a["mesh_properties"] == b["mesh_properties"] and a["custom_normals"] == b["custom_normals"] and uniform_same
    attribute_results[name] = {"added": extra, "removed": removed, "material_index_metadata": [layer.get("domain"), layer.get("type")], "material_values": sorted(set(layer.get("values", []))), "selection_sharp_values": other_flags, "UV_equal": a["uv_layers"] == b["uv_layers"], "color_equal": a["color_layers"] == b["color_layers"], "custom_normals_equal": a["custom_normals"] == b["custom_normals"], "passed_semantic_storage_check": ok}
checks["native_material_storage_semantically_same"] = all(v["passed_semantic_storage_check"] for v in attribute_results.values())

base_topology = topology(actual["candidate_targets"][BASE]["evaluated"])
shoe_topology = topology(actual["candidate_targets"][SHOE]["evaluated"])
checks["both_closed_oriented_positive_solids"] = all(r["nonmanifold_edges"] == r["orientation_errors"] == r["degenerate_triangles"] == r["duplicate_triangles"] == 0 and len(r["components"]) == 1 and r["signed_volume_m3"] > 0 for r in (base_topology, shoe_topology))

result = {"scope": "C independently audited actual saved B28/B32 raw/evaluated extraction; contact and pair intersection audits are separate", "checks": checks, "passed": all(checks.values()), "source_candidate_counts": [actual["source_snapshot"]["counts"], actual["candidate_snapshot"]["counts"]], "broad_phase_neighbors": expected_neighbors, "base": {"source_vertices": len(old["vertices"]), "candidate_vertices": len(new["vertices"]), "source_polygons": len(old["polygons"]), "candidate_polygons": len(new["polygons"]), "protected_missing": missing, "protected_matched": len(matched), "new_polygon_indices": new_face_indices, "old_boundary_edges": len(old_boundary), "new_boundary_edges": len(new_boundary), "old_outer_normal_variation": old_outer, "new_outer_normal_variation": new_outer, "new_inner_normal_variation": new_inner, "topology": base_topology}, "shoe": {"XY_changed_ids": shoe_xy_changes, "upper_changed_ids": shoe_upper_changes, "lower_Z_changed_ids": shoe_lower_z_changes, "topology": shoe_topology}, "native_layers": attribute_results, "scene_evaluated_triangles": actual["candidate_scene_evaluated_triangles"]}
(RUN / "data/structure_audit.json").write_text(json.dumps(result, indent=2))
print(json.dumps({"passed": result["passed"], "checks": checks, "neighbors": expected_neighbors, "new_outer": new_outer, "old_outer": old_outer, "shoe_lower_Z_changed": len(shoe_lower_z_changes)}))
raise SystemExit(0 if result["passed"] else 1)
