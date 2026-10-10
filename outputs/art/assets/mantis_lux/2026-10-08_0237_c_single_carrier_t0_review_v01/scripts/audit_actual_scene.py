#!/usr/bin/env python3
"""Independent C geometry audit of C-extracted, actually reopened Blender data."""

import json
import math
from collections import defaultdict
from pathlib import Path

from shapely import set_precision
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


RUN = Path(__file__).resolve().parents[1]
data = json.loads((RUN / "data/actual_scene.json").read_text())
out = RUN / "data/actual_audit.json"
# Blender Vector arithmetic stores intermediate world coordinates as float32.
# At Z≈239m its ULP is 1.53e-5m; the measured reconstruction maximum is
# 3.15e-5m. This bookkeeping bound is separate from the unchanged 0.02m
# bearing and 0.0001m source-plane agreement requirements.
SAMPLE_RECONSTRUCTION_TOLERANCE = 5e-5
target = data["geometry"]["target"]
base = data["geometry"]["base"]
backing = data["geometry"]["backing"]


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def triangle_xyz(geometry, tri):
    return [geometry["vertices"][i] for i in tri["vertices"]]


def normal_and_area(xyz):
    n = cross(sub(xyz[1], xyz[0]), sub(xyz[2], xyz[0]))
    return n, norm(n) / 2


def source_height(xyz, xy):
    a, b, c = xyz
    den = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(den) < 1e-12:
        return None
    u = ((xy[0] - a[0]) * (c[1] - a[1]) - (xy[1] - a[1]) * (c[0] - a[0])) / den
    v = ((b[0] - a[0]) * (xy[1] - a[1]) - (b[1] - a[1]) * (xy[0] - a[0])) / den
    return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])


def xy_edge_margin(xyz, xy):
    points = [p[:2] for p in xyz]
    den = (points[1][0] - points[0][0]) * (points[2][1] - points[0][1]) - (points[1][1] - points[0][1]) * (points[2][0] - points[0][0])
    sign = 1 if den > 0 else -1
    margins = []
    for a, b in zip(points, points[1:] + points[:1]):
        edge_len = math.dist(a, b)
        if edge_len:
            margins.append(sign * ((b[0] - a[0]) * (xy[1] - a[1]) - (b[1] - a[1]) * (xy[0] - a[0])) / edge_len)
    return min(margins) if margins else -math.inf


def sample_expected(tri_xyz, weights):
    return [sum(tri_xyz[j][axis] * weights[j] for j in range(3)) / 6 for axis in range(3)]


triangles = target["triangles"]
vertices = target["vertices"]
roles = {"lower": [], "top": [], "wall": [], "unknown": []}
areas = []
for i, tri in enumerate(triangles):
    xyz = triangle_xyz(target, tri)
    n, area = normal_and_area(xyz)
    areas.append(area)
    xy_area2 = abs(n[2])
    if all(abs(p[2] - 239.0) <= 0.0001 for p in xyz) and n[2] > 1e-8:
        role = "top"
    elif n[2] < -1e-8 and max(p[2] for p in xyz) < 238.9999:
        role = "lower"
    elif xy_area2 <= 1e-8:
        role = "wall"
    else:
        role = "unknown"
    roles[role].append(i)

source_top = []
for i, tri in enumerate(base["triangles"]):
    xyz = triangle_xyz(base, tri)
    n, area = normal_and_area(xyz)
    if n[2] > 1e-8 and area > 1e-8:
        box = (min(p[0] for p in xyz), min(p[1] for p in xyz), max(p[0] for p in xyz), max(p[1] for p in xyz))
        source_top.append((i, xyz, box))


def source_hits(xy):
    result = []
    for i, xyz, box in source_top:
        if xy[0] < box[0] - 0.0001 or xy[0] > box[2] + 0.0001 or xy[1] < box[1] - 0.0001 or xy[1] > box[3] + 0.0001:
            continue
        margin = xy_edge_margin(xyz, xy)
        if margin >= -0.0001:
            z = source_height(xyz, xy)
            if z is not None:
                result.append((z, i, margin))
    return result


lower_results = {"samples": 0, "missing_source": 0, "missing_rays": 0, "source_layer_failures": 0,
                 "source_id_failures": 0, "analytic_gap_failures": 0, "ray_gap_failures": 0,
                 "sample_coordinate_failures": 0, "maximum_sample_reconstruction_error": 0,
                 "minimum_gap": math.inf, "maximum_gap": -math.inf,
                 "worst_examples": []}
for row in data["ray_samples"]["lower"]:
    lower_results["samples"] += 1
    tri_index = row["triangle"]
    xyz = triangle_xyz(target, triangles[tri_index])
    p = row["point"]
    reconstruction_error = math.dist(p, sample_expected(xyz, row["weights"]))
    lower_results["maximum_sample_reconstruction_error"] = max(lower_results["maximum_sample_reconstruction_error"], reconstruction_error)
    if tri_index not in roles["lower"] or reconstruction_error > SAMPLE_RECONSTRUCTION_TOLERANCE:
        lower_results["sample_coordinate_failures"] += 1
    hits = source_hits(p[:2])
    if not hits:
        lower_results["missing_source"] += 1
        continue
    z = max(h[0] for h in hits)
    gap = p[2] - z
    lower_results["minimum_gap"] = min(lower_results["minimum_gap"], gap)
    lower_results["maximum_gap"] = max(lower_results["maximum_gap"], gap)
    if abs(gap - 0.005) > 0.0001 or abs(gap) > 0.02:
        lower_results["analytic_gap_failures"] += 1
    candidate_ids = {h[1] for h in hits if abs(h[0] - z) <= 0.0001}
    for direction in ("down", "up"):
        ray = row[direction]
        if ray["triangle"] is None:
            lower_results["missing_rays"] += 1
            continue
        if ray["triangle"] not in candidate_ids:
            lower_results["source_id_failures"] += 1
        rz = ray["point"][2]
        if abs(rz - z) > 0.0001:
            lower_results["source_layer_failures"] += 1
        if abs(p[2] - rz) > 0.02 or abs((p[2] - rz) - gap) > 0.0001 or ray["normal"][2] <= 0:
            lower_results["ray_gap_failures"] += 1
    if any(lower_results[k] for k in ("analytic_gap_failures", "source_id_failures", "source_layer_failures", "ray_gap_failures")) and len(lower_results["worst_examples"]) < 5:
        lower_results["worst_examples"].append({"target_triangle": tri_index, "point": p, "analytic_gap": gap,
                                                "source_ids": sorted(candidate_ids), "ray_ids": [row[x]["triangle"] for x in ("down", "up")]})

top_results = {"samples": 0, "missing_rays": 0, "gap_failures": 0, "normal_failures": 0,
               "sample_coordinate_failures": 0, "maximum_sample_reconstruction_error": 0,
               "minimum_gap": math.inf, "maximum_gap": -math.inf}
for row in data["ray_samples"]["top"]:
    top_results["samples"] += 1
    xyz = triangle_xyz(target, triangles[row["triangle"]])
    p = row["point"]
    reconstruction_error = math.dist(p, sample_expected(xyz, row["weights"]))
    top_results["maximum_sample_reconstruction_error"] = max(top_results["maximum_sample_reconstruction_error"], reconstruction_error)
    if row["triangle"] not in roles["top"] or reconstruction_error > SAMPLE_RECONSTRUCTION_TOLERANCE:
        top_results["sample_coordinate_failures"] += 1
    ray = row["up"]
    if ray["triangle"] is None:
        top_results["missing_rays"] += 1
        continue
    gap = ray["point"][2] - p[2]
    top_results["minimum_gap"] = min(top_results["minimum_gap"], gap)
    top_results["maximum_gap"] = max(top_results["maximum_gap"], gap)
    if gap < -0.0001 or gap > 0.02:
        top_results["gap_failures"] += 1
    if ray["normal"][2] >= 0:
        top_results["normal_failures"] += 1

edges = defaultdict(list)
graph = {i: set() for i in range(len(vertices))}
duplicate_faces = 0
seen_faces = set()
for i, tri in enumerate(triangles):
    ids = tri["vertices"]
    key = tuple(sorted(ids))
    if key in seen_faces:
        duplicate_faces += 1
    seen_faces.add(key)
    for a, b in zip(ids, ids[1:] + ids[:1]):
        edges[tuple(sorted((a, b)))].append((a, b))
        graph[a].add(b)
        graph[b].add(a)
unvisited = set(graph)
components = []
while unvisited:
    todo = [next(iter(unvisited))]
    seen = set()
    while todo:
        v = todo.pop()
        if v not in seen:
            seen.add(v)
            todo.extend(graph[v] - seen)
    unvisited -= seen
    components.append(len(seen))
reference = vertices[0]
volume = sum(dot(sub(triangle_xyz(target, tri)[0], reference),
                 cross(sub(triangle_xyz(target, tri)[1], reference), sub(triangle_xyz(target, tri)[2], reference))) / 6
             for tri in triangles)
topology = {
    "vertices": len(vertices), "triangles": len(triangles), "roles": {k: len(v) for k, v in roles.items()},
    "nonmanifold_edges": sum(len(uses) != 2 for uses in edges.values()),
    "inconsistent_edge_orientation": sum(len(uses) == 2 and uses[0] != tuple(reversed(uses[1])) for uses in edges.values()),
    "degenerate_triangles": sum(a <= 1e-8 for a in areas), "duplicate_faces": duplicate_faces,
    "components": components, "signed_volume": volume,
    "minimum_real_thickness": min(239.0 - p[2] for i in roles["lower"] for p in triangle_xyz(target, triangles[i])),
    "maximum_real_thickness": max(239.0 - p[2] for i in roles["lower"] for p in triangle_xyz(target, triangles[i])),
}

start = 2 * math.pi * 5.025 / 24 + 0.01
stop = 2 * math.pi * 5.975 / 24 - 0.01
angles = [start + (stop - start) * i / 8 for i in range(9)]
outer = [(162 * math.cos(a), -67.5 + 162 * math.sin(a)) for a in angles]
inner = [(152 * math.cos(a), -67.5 + 152 * math.sin(a)) for a in reversed(angles)]
nominal = Polygon(outer + inner)
lower_polys = [Polygon([vertices[j][:2] for j in triangles[i]["vertices"]]) for i in roles["lower"]]
actual_union = unary_union([set_precision(poly, 1e-7) for poly in lower_polys])
nominal_snapped = set_precision(nominal, 1e-7)
actual_components = [actual_union] if actual_union.geom_type == "Polygon" else list(actual_union.geoms)
projection = {
    "actual_area": actual_union.area, "nominal_area": nominal.area,
    "relative_area_error": abs(actual_union.area - nominal.area) / nominal.area,
    "missing_area": nominal_snapped.difference(actual_union).area,
    "outside_area": actual_union.difference(nominal_snapped).area,
    "positive_overlap_area": max(0.0, sum(p.area for p in lower_polys) - actual_union.area),
    "actual_boundary_within_0_0001": actual_union.boundary.difference(nominal_snapped.boundary.buffer(0.0001)).length < 1e-7,
    "nominal_boundary_within_0_0001": nominal_snapped.boundary.difference(actual_union.boundary.buffer(0.0001)).length < 1e-7,
    "discrete_boundary_hausdorff": actual_union.boundary.hausdorff_distance(nominal_snapped.boundary),
    "connected_projected_components": len(actual_components),
    "interior_holes": sum(len(poly.interiors) for poly in actual_components),
}


def segment_triangle(p0, p1, xyz):
    direction = sub(p1, p0)
    edge1 = sub(xyz[1], xyz[0])
    edge2 = sub(xyz[2], xyz[0])
    h = cross(direction, edge2)
    det = dot(edge1, h)
    if abs(det) < 1e-10:
        return None
    inv = 1 / det
    s = sub(p0, xyz[0])
    u = inv * dot(s, h)
    if u < -1e-7 or u > 1 + 1e-7:
        return None
    q = cross(s, edge1)
    v = inv * dot(direction, q)
    if v < -1e-7 or u + v > 1 + 1e-7:
        return None
    t = inv * dot(edge2, q)
    if t < -1e-7 or t > 1 + 1e-7:
        return None
    return tuple(p0[k] + t * direction[k] for k in range(3))


def legal_shared_contact(point, shared_ids):
    shared = [vertices[j] for j in shared_ids]
    if any(math.dist(point, vertex) < 1e-5 for vertex in shared):
        return True
    if len(shared) >= 2:
        a, b = shared[:2]
        direction = sub(b, a)
        u = dot(sub(point, a), direction) / dot(direction, direction)
        closest = tuple(a[k] + u * direction[k] for k in range(3))
        if -1e-6 <= u <= 1 + 1e-6 and math.dist(point, closest) < 1e-5:
            return True
    return False


prepared = []
for i, tri in enumerate(triangles):
    xyz = triangle_xyz(target, tri)
    n, _ = normal_and_area(xyz)
    aabb = [(min(p[k] for p in xyz), max(p[k] for p in xyz)) for k in range(3)]
    prepared.append((xyz, n, aabb, set(tri["vertices"])))
self_pairs = {"all_pairs": len(triangles) * (len(triangles) - 1) // 2, "aabb_candidates": 0,
              "coplanar_tested": 0, "noncoplanar_tested": 0, "unexpected_count": 0, "examples": []}
for i in range(len(prepared)):
    xyz_a, n_a, box_a, ids_a = prepared[i]
    for j in range(i + 1, len(prepared)):
        xyz_b, n_b, box_b, ids_b = prepared[j]
        if any(box_a[k][1] < box_b[k][0] - 1e-7 or box_b[k][1] < box_a[k][0] - 1e-7 for k in range(3)):
            continue
        self_pairs["aabb_candidates"] += 1
        shared = ids_a & ids_b
        unit_a = tuple(x / norm(n_a) for x in n_a)
        unit_b = tuple(x / norm(n_b) for x in n_b)
        coplanar = norm(cross(unit_a, unit_b)) < 1e-6 and all(abs(dot(sub(p, xyz_a[0]), unit_a)) < 1e-5 for p in xyz_b)
        unexpected = False
        if coplanar:
            self_pairs["coplanar_tested"] += 1
            drop = max(range(3), key=lambda k: abs(unit_a[k]))
            keep = [k for k in range(3) if k != drop]
            pa = Polygon([[p[k] for k in keep] for p in xyz_a])
            pb = Polygon([[p[k] for k in keep] for p in xyz_b])
            unexpected = pa.intersection(pb).area > 1e-8
        else:
            self_pairs["noncoplanar_tested"] += 1
            for edges_xyz, face_xyz in ((xyz_a, xyz_b), (xyz_b, xyz_a)):
                for p0, p1 in zip(edges_xyz, edges_xyz[1:] + edges_xyz[:1]):
                    point = segment_triangle(p0, p1, face_xyz)
                    if point is not None and not legal_shared_contact(point, shared):
                        unexpected = True
                        break
                if unexpected:
                    break
        if unexpected:
            self_pairs["unexpected_count"] += 1
            if len(self_pairs["examples"]) < 10:
                self_pairs["examples"].append([i, j])

checks = {
    "source_candidate_bytes_unchanged": data["source_sha256_before"] == data["source_sha256_after"] and data["candidate_sha256_before"] == data["candidate_sha256_after"],
    "non_targets_exact": data["non_target_checked"] == 1942 and not data["changed_non_targets"],
    "target_nonmesh_exact": data["target_non_mesh_properties_equal"],
    "materials_world_lights_cameras_exact": all(data[x] for x in ("materials_equal", "worlds_equal", "lights_equal", "cameras_equal")),
    "surface_roles_complete": bool(roles["lower"] and roles["top"] and roles["wall"]) and not roles["unknown"],
    "all_lower_three_way": lower_results["samples"] == 28 * len(roles["lower"]) and all(lower_results[x] == 0 for x in ("missing_source", "missing_rays", "source_layer_failures", "source_id_failures", "analytic_gap_failures", "ray_gap_failures", "sample_coordinate_failures")),
    "all_top_backing": top_results["samples"] == 28 * len(roles["top"]) and all(top_results[x] == 0 for x in ("missing_rays", "gap_failures", "normal_failures", "sample_coordinate_failures")),
    "positive_thickness": topology["minimum_real_thickness"] > 0,
    "closed_orientable_single_solid": topology["nonmanifold_edges"] == topology["inconsistent_edge_orientation"] == topology["degenerate_triangles"] == topology["duplicate_faces"] == 0 and len(topology["components"]) == 1 and topology["signed_volume"] > 0,
    "no_self_intersection": self_pairs["unexpected_count"] == 0 and self_pairs["aabb_candidates"] > 0,
    "nominal_projection": projection["relative_area_error"] <= 1e-6 and projection["positive_overlap_area"] < 1e-5 and projection["missing_area"] < 1e-4 and projection["outside_area"] < 1e-4 and projection["actual_boundary_within_0_0001"] and projection["nominal_boundary_within_0_0001"] and projection["connected_projected_components"] == 1 and projection["interior_holes"] == 0,
    "scene_budget": data["candidate_counts"]["objects"] <= 3600 and data["evaluated_scene_triangles"] <= 400000,
}
result = {"checks": checks, "passed": all(checks.values()), "lower": lower_results, "top": top_results,
          "topology": topology, "projection": projection, "self_pairs": self_pairs,
          "scene_counts": data["candidate_counts"], "evaluated_scene_triangles": data["evaluated_scene_triangles"],
          "scope": "C independent analysis of actual Blender extraction; one carrier only"}
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({"passed": result["passed"], "checks": checks, "roles": topology["roles"],
                  "lower_samples": lower_results["samples"], "top_samples": top_results["samples"],
                  "self_aabb_candidates": self_pairs["aabb_candidates"]}, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)
