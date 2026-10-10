"""Build one conforming carrier06 shell from the frozen actual source triangles.

This runs in system Python with Shapely 2.0.7. Blender applies the resulting
world-space vertex/face payload without moving any other scene object.
"""
import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import polygonize, unary_union

HERE = Path(__file__).resolve().parent.parent
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
SOURCE = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1741_core_checkpoint_sector06_probe_v36/data"
ACTUAL = SOURCE / "actual_sector06.json"
STATS = SOURCE / "completed_scope_stats.json"
EXPECTED_ACTUAL = "562112d7655c380d80e155398c1bbd0b2887de493fa9e6b3b7ce2b41730300f0"
assert hashlib.sha256(ACTUAL.read_bytes()).hexdigest() == EXPECTED_ACTUAL

actual = json.loads(ACTUAL.read_text())
stats = json.loads(STATS.read_text())
old = actual["B16.core.contact.carrier.06"]["evaluated"]
base = actual["B14.core.base.06"]["evaluated"]
old_top = [Polygon(t["xy"]) for t in old["triangles"]
           if t["role"] == "upper" and max(abs(p[2] - 239) for p in t["xyz"]) < 1e-5]
assert len(old_top) == 250
footprint = unary_union(old_top)
assert footprint.geom_type == "Polygon" and not footprint.interiors and footprint.is_valid
assert abs(footprint.area - 359.0259094749436) < 1e-7
source_ids = stats["carrier_local_support_source_face_ids"]
assert len(source_ids) == 50
source_triangles = [base["triangles"][i] for i in source_ids]
source_polys = [Polygon(t["xy"]) for t in source_triangles]
cells = [footprint.intersection(p) for p in source_polys]
assert all(c.geom_type == "Polygon" and not c.interiors and c.area > 1e-10 for c in cells)
assert footprint.difference(unary_union(cells)).area < 1e-8
assert abs(sum(c.area for c in cells) - footprint.area) < 1e-8

# Node every source boundary against every other boundary before polygonizing.
# This makes top/bottom and every source cell use the same planar edge graph.
linework = unary_union([c.boundary for c in cells])
pieces = [p for p in polygonize(linework) if p.area > 1e-10 and footprint.covers(p.representative_point())]
assert pieces and abs(sum(p.area for p in pieces) - footprint.area) < 1e-7
assert unary_union(pieces).symmetric_difference(footprint).area < 1e-7
assert all(p.geom_type == "Polygon" and not p.interiors for p in pieces)


def signed_area(points):
    return sum(x * points[(i + 1) % len(points)][1] - points[(i + 1) % len(points)][0] * y
               for i, (x, y) in enumerate(points)) / 2


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def inside_closed(p, a, b, c, epsilon=1e-11):
    return cross(a, b, p) >= -epsilon and cross(b, c, p) >= -epsilon and cross(c, a, p) >= -epsilon


def earclip(poly):
    points = [tuple(map(float, p)) for p in list(poly.exterior.coords)[:-1]]
    assert len(points) >= 3
    if signed_area(points) < 0:
        points.reverse()
    indices = list(range(len(points)))
    triangles = []
    for _ in range(len(points) - 3):
        ear = None
        for k in range(len(indices)):
            ia, ib, ic = indices[k - 1], indices[k], indices[(k + 1) % len(indices)]
            a, b, c = points[ia], points[ib], points[ic]
            if cross(a, b, c) <= 1e-11:
                continue
            if any(inside_closed(points[j], a, b, c) for j in indices if j not in (ia, ib, ic)):
                continue
            ear = (k, ia, ib, ic)
            break
        assert ear is not None, ("earclip_stalled", len(points), len(indices), poly.wkt[:300])
        k, ia, ib, ic = ear
        triangles.append((points[ia], points[ib], points[ic]))
        del indices[k]
    triangles.append(tuple(points[j] for j in indices))
    assert abs(sum(signed_area(t) for t in triangles) - poly.area) < 1e-8
    return triangles


def source_z(tri, x, y):
    a, b, c = tri["xyz"]
    denominator = cross(a, b, c)
    assert abs(denominator) > 1e-11
    w_b = cross(a, (x, y), c) / denominator
    w_c = cross(a, b, (x, y)) / denominator
    return a[2] * (1 - w_b - w_c) + b[2] * w_b + c[2] * w_c


vertices_xy = []
xy_to_id = {}
tri_faces = []
owners = []
for piece in pieces:
    p = piece.representative_point()
    candidates = [i for i, poly in enumerate(source_polys) if poly.buffer(1e-8).covers(p)]
    assert len(candidates) == 1, ("ambiguous_source", len(candidates), p.x, p.y)
    owner = candidates[0]
    for tri in earclip(piece):
        ids = []
        for x, y in tri:
            key = (round(x, 8), round(y, 8))
            if key not in xy_to_id:
                xy_to_id[key] = len(vertices_xy)
                vertices_xy.append([x, y])
            ids.append(xy_to_id[key])
        assert len(set(ids)) == 3
        tri_faces.append(ids)
        owners.append(owner)

# A common XY vertex may lie on an actual source edge. Neighboring planar
# source faces must give matching Z there; choosing either is then harmless.
source_for_vertex = {}
for face, owner in zip(tri_faces, owners):
    for i in face:
        source_for_vertex.setdefault(i, set()).add(owner)
bottom = []
max_source_edge_z_disagreement = 0.0
for i, (x, y) in enumerate(vertices_xy):
    heights = [source_z(source_triangles[o], x, y) for o in sorted(source_for_vertex[i])]
    max_source_edge_z_disagreement = max(max_source_edge_z_disagreement, max(heights) - min(heights))
    bottom.append(sum(heights) / len(heights) + 0.005)
assert max_source_edge_z_disagreement < 1e-4
assert max(bottom) < 239

n = len(vertices_xy)
vertices = [[x, y, bottom[i]] for i, (x, y) in enumerate(vertices_xy)]
vertices += [[x, y, 239.0] for x, y in vertices_xy]
faces = [[c, b, a] for a, b, c in tri_faces]  # lower, outward down
faces += [[a + n, b + n, c + n] for a, b, c in tri_faces]  # top
edge_counts = {}
for a, b, c in tri_faces:
    for edge in ((a, b), (b, c), (c, a)):
        undirected = tuple(sorted(edge))
        edge_counts.setdefault(undirected, []).append(edge)
boundary_edges = [uses[0] for uses in edge_counts.values() if len(uses) == 1]
assert boundary_edges and all(len(uses) in (1, 2) for uses in edge_counts.values())
assert all(uses[0] == tuple(reversed(uses[1])) for uses in edge_counts.values() if len(uses) == 2)
for a, b in boundary_edges:
    faces.append([a, b, b + n, a + n])

# Combinatorial manifoldness precedes Blender and independent actual checks.
closed_edges = {}
for face in faces:
    for a, b in zip(face, face[1:] + face[:1]):
        closed_edges.setdefault(tuple(sorted((a, b))), []).append((a, b))
assert all(len(uses) == 2 and uses[0] == tuple(reversed(uses[1])) for uses in closed_edges.values())
area = sum(abs(signed_area([vertices_xy[i] for i in f])) for f in tri_faces)
assert abs(area - footprint.area) < 1e-7
min_thickness = 239 - max(bottom)
assert min_thickness > 0

out = {
    "source_checkpoint_sha256": "0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f",
    "actual_extraction_sha256": EXPECTED_ACTUAL,
    "method": "actual_top_union_overlay_50_actual_source_triangles_common_conforming_graph",
    "source_triangle_ids": source_ids,
    "vertices_world": vertices,
    "faces": faces,
    "counts": {"xy_vertices": n, "vertices": len(vertices), "top_triangles": len(tri_faces), "lower_triangles": len(tri_faces), "side_quads": len(boundary_edges), "faces": len(faces)},
    "footprint_area_m2": footprint.area,
    "top_boundary_vertices_old": len(footprint.exterior.coords) - 1,
    "top_boundary_edges_new": len(boundary_edges),
    "min_vertical_thickness_m": min_thickness,
    "max_source_edge_z_disagreement_m": max_source_edge_z_disagreement,
    "source_cells": len(cells),
    "polygonized_pieces": len(pieces),
    "non_target_changes": 0,
}
path = HERE / "data/module_mesh.json"
path.write_text(json.dumps(out, separators=(",", ":")) + "\n")
print(json.dumps({"mesh_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "counts": out["counts"], "area": area, "min_thickness": min_thickness, "max_source_edge_z_disagreement": max_source_edge_z_disagreement}))
