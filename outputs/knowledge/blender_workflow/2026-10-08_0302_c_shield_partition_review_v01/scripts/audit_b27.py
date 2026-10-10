#!/usr/bin/env python3
"""Independent read-only numeric bridge/source audit after B27 handoff freezes."""

import argparse
import hashlib
import json
import math
import struct
from collections import defaultdict, deque
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree


def root_from_here():
    for p in Path(__file__).resolve().parents:
        if (p / "AGENTS.md").is_file():
            return p
    raise RuntimeError("AGENTS.md not found")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def height(xyz, x, y):
    a, b, c = xyz
    ux, uy, uz = [b[i] - a[i] for i in range(3)]
    vx, vy, vz = [c[i] - a[i] for i in range(3)]
    den = ux * vy - uy * vx
    if abs(den) < 1e-12:
        return None
    dx, dy = x - a[0], y - a[1]
    return a[2] + (dx * vy - dy * vx) / den * uz + (ux * dy - uy * dx) / den * vz


def slope_and_normal_thickness(xyz):
    a, b, c = xyz
    ux, uy, uz = [b[i] - a[i] for i in range(3)]
    vx, vy, vz = [c[i] - a[i] for i in range(3)]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    return 3 * abs(nz) / math.sqrt(nx * nx + ny * ny + nz * nz)


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


parser = argparse.ArgumentParser()
parser.add_argument("candidate", help="frozen B27 candidate JSON, relative to project root")
parser.add_argument("updated", help="frozen B27 updated complete partition JSON, relative to project root")
args = parser.parse_args()
root = root_from_here()
run = Path(__file__).resolve().parents[1]
b26 = root / "outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26"
b27 = root / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27"
source_run = root / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23"
fixed = json.loads((b27 / "data/fixed_handoff.json").read_text())
proposal = json.loads((root / args.candidate).read_text())
old = json.loads((b26 / "data/candidate_proposal_v2.json").read_text())
updated = json.loads((root / args.updated).read_text())
source = json.loads((source_run / "data/source_geometry.json").read_text())

hash_checks = []
for category in ("files", "inputs"):
    for item in fixed[category]:
        p = root / item["path"]
        hash_checks.append({"kind": category, "path": item["path"],
                            "match": p.is_file() and sha(p) == item["sha256"] and
                            ("bytes" not in item or p.stat().st_size == item["bytes"])})

inner = old["plates"]["B14.shield.inner.1"]
old_main_spec = inner["parts"][0]["geometry"]
old_main = Polygon(old_main_spec["boundary"], old_main_spec["holes"])
slot = Polygon(proposal["slot_polygon"])
local = Polygon(proposal["local_boundary"])
new_main = old_main.union(local)
others = [Polygon(x["geometry"]["boundary"], x["geometry"]["holes"])
          for x in inner["parts"][1:]]
root_part = old["plates"]["B14.shield.root.1"]["parts"][0]
root_geom = Polygon(root_part["geometry"]["boundary"], root_part["geometry"]["holes"])
feet = [foot for group in old["plates"].values() for part in group["parts"] for foot in part["feet"]]
foot_overlaps = {foot["id"]: local.intersection(Polygon(foot["polygon_xy"])).area for foot in feet}
updated_inner = updated["plates"]["B14.shield.inner.1"]
updated_main = updated_inner["parts"][0]
updated_main_geometry = Polygon(updated_main["geometry"]["boundary"],
                                updated_main["geometry"]["holes"])
updated_gap_polys = [Polygon(g["boundary"], g["holes"]) for g in updated_inner["proposed_gaps"]]
updated_gap_union = unary_union(updated_gap_polys)
expected_gap = Polygon(inner["original_polygon"]).difference(
    unary_union([updated_main_geometry] + others))
protected_exact = {
    "root": updated["plates"]["B14.shield.root.1"] == old["plates"]["B14.shield.root.1"],
    "inner_original_boundary": updated_inner["original_polygon"] == inner["original_polygon"],
    "inner_edge_2": updated_inner["parts"][1] == inner["parts"][1],
    "inner_edge_3": updated_inner["parts"][2] == inner["parts"][2],
    "all_12_feet": [f for group in updated["plates"].values()
                    for part in group["parts"] for f in part["feet"]] == feet,
    "two_partition_seams": updated_inner["seams"] == inner["seams"],
}

surfaces = proposal["surfaces"]
surface_polys = [Polygon([v[:2] for v in s["bottom_vertices"]]) for s in surfaces]
surface_union = unary_union(surface_polys)
surface_tree = STRtree(surface_polys)
surface_area_sum = sum(p.area for p in surface_polys)
normal_errors = [abs(slope_and_normal_thickness(s["bottom_vertices"]) - s["normal_thickness"])
                 for s in surfaces]
plane_errors = [max(abs(height(s["bottom_vertices"], *v[:2]) - v[2])
                    for v in s["bottom_vertices"]) for s in surfaces]
rounded_vertices = [tuple(tuple(f32(c) for c in v) for v in s["bottom_vertices"])
                    for s in surfaces]
rounded_polys = [Polygon([v[:2] for v in tri]) for tri in rounded_vertices]
rounded_degenerate = [i for i, p in enumerate(rounded_polys) if p.area <= 1e-9]
rounded_orientations = [((tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) -
                         (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0]))
                        for tri in rounded_vertices]
rounded_edge_to_triangles = defaultdict(list)
for i, tri in enumerate(rounded_vertices):
    for j in range(3):
        edge = tuple(sorted((tri[j], tri[(j + 1) % 3])))
        rounded_edge_to_triangles[edge].append(i)
boundary_edges = [edge for edge, faces in rounded_edge_to_triangles.items() if len(faces) == 1]
rounded_boundary_max_distance = max(
    (max(local.boundary.distance(Point(v[:2])) for v in edge) for edge in boundary_edges),
    default=math.inf)
adjacency = [set() for _ in surfaces]
for faces in rounded_edge_to_triangles.values():
    if len(faces) == 2:
        adjacency[faces[0]].add(faces[1])
        adjacency[faces[1]].add(faces[0])
remaining = set(range(len(surfaces)))
connected_components = 0
while remaining:
    connected_components += 1
    start = remaining.pop()
    queue = deque([start])
    while queue:
        for other in adjacency[queue.popleft()]:
            if other in remaining:
                remaining.remove(other)
                queue.append(other)
rounded_union = unary_union(rounded_polys)

old_pieces = inner["parts"][0]["source_pieces"]
old_piece_polys = [Polygon(x["polygon"]["boundary"], x["polygon"]["holes"])
                   for x in old_pieces]
old_piece_tree = STRtree(old_piece_polys)
rounded_boundary_vertices = set(v for edge in boundary_edges for v in edge)
rounded_boundary_join_missing_old = 0
rounded_boundary_join_max_error = 0.0
for vx, vy, vz in rounded_boundary_vertices:
    pt = Point(vx, vy)
    heights = [old_pieces[int(i)]["plane"][0] * vx
               + old_pieces[int(i)]["plane"][1] * vy
               + old_pieces[int(i)]["plane"][2] + 0.25
               for i in old_piece_tree.query(pt.buffer(1e-4))
               if old_piece_polys[int(i)].buffer(1e-4).covers(pt)]
    if not heights:
        rounded_boundary_join_missing_old += 1
    else:
        rounded_boundary_join_max_error = max(
            rounded_boundary_join_max_error, min(abs(vz - z) for z in heights))
edge_samples = 0
edge_compared = 0
edge_missing_bridge = 0
edge_missing_old = 0
edge_max_bottom_error = 0.0
for a, b in zip(proposal["local_boundary"], proposal["local_boundary"][1:]):
    length = math.dist(a, b)
    count = max(1, math.ceil(length))
    for j in range(count + 1):
        t = j / count
        x, y = a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t
        pt = Point(x, y)
        edge_samples += 1
        surface_heights = [height(surfaces[int(i)]["bottom_vertices"], x, y)
                           for i in surface_tree.query(pt.buffer(1e-6))
                           if surface_polys[int(i)].buffer(1e-6).covers(pt)]
        if not surface_heights:
            edge_missing_bridge += 1
            continue
        old_heights = [old_pieces[int(i)]["plane"][0] * x
                       + old_pieces[int(i)]["plane"][1] * y
                       + old_pieces[int(i)]["plane"][2] + 0.25
                       for i in old_piece_tree.query(pt.buffer(1e-5))
                       if old_piece_polys[int(i)].buffer(1e-5).covers(pt)]
        if not old_heights:
            edge_missing_old += 1
            continue
        edge_compared += 1
        edge_max_bottom_error = max(edge_max_bottom_error,
                                    min(abs(z1 - z2) for z1 in surface_heights for z2 in old_heights))

raw_records = []
projected_vertical_intersections = []
original_raw_triangle_count = 0
for obj in ("hull.upper", "hull.lower", "ext.repair_skin.upper", "ext.repair_skin.lower"):
    data = source[obj]
    original_raw_triangle_count += len(data["triangles"])
    for i, tri in enumerate(data["triangles"]):
        xyz = [data["vertices"][j] for j in tri["vertex_indices"]]
        p = Polygon([v[:2] for v in xyz])
        if p.area > 1e-12:
            raw_records.append((obj, i, tri["polygon_index"], p, xyz))
        else:
            line = LineString([v[:2] for v in xyz])
            if line.intersection(local).length > 1e-9:
                projected_vertical_intersections.append((obj, i, tri["polygon_index"],
                                                         line.intersection(local).length))
raw_polys = [x[3] for x in raw_records]
raw_tree = STRtree(raw_polys)
source_clips = [raw_polys[int(i)].intersection(local) for i in raw_tree.query(local)]
raw_source_union = unary_union([p for p in source_clips if p.area > 1e-12])
hull_clips = [raw_polys[int(i)].intersection(local) for i in raw_tree.query(local)
              if raw_records[int(i)][0] == "hull.upper"]
hull_source_union = unary_union([p for p in hull_clips if p.area > 1e-12])

raw_intersections = 0
min_gap = math.inf
max_gap = -math.inf
max_gap_hull_upper = -math.inf
rounded_raw_intersections = 0
rounded_min_gap = math.inf
negative_witness = None
source_ids = set()
for s, surface_poly in zip(surfaces, surface_polys):
    bottom_xyz = s["bottom_vertices"]
    for idx in raw_tree.query(surface_poly):
        obj, tri_idx, poly_idx, source_poly, source_xyz = raw_records[int(idx)]
        if not source_poly.intersects(surface_poly):
            continue
        cut = source_poly.intersection(surface_poly)
        if cut.area <= 1e-10:
            continue
        raw_intersections += 1
        source_ids.add((obj, tri_idx, poly_idx))
        pieces = [cut] if cut.geom_type == "Polygon" else list(cut.geoms)
        for piece in pieces:
            if piece.geom_type != "Polygon":
                continue
            for x, y in piece.exterior.coords:
                bottom = height(bottom_xyz, x, y)
                raw_z = height(source_xyz, x, y)
                if bottom is None or raw_z is None:
                    continue
                gap = bottom - raw_z
                if gap < min_gap:
                    min_gap = gap
                    negative_witness = {"xy": [x, y], "source": [obj, tri_idx, poly_idx],
                                        "surface": s["id"], "gap": gap}
                max_gap = max(max_gap, gap)
                if obj == "hull.upper":
                    max_gap_hull_upper = max(max_gap_hull_upper, gap)
for tri, surface_poly in zip(rounded_vertices, rounded_polys):
    if surface_poly.area <= 1e-9:
        continue
    for idx in raw_tree.query(surface_poly):
        _, _, _, source_poly, source_xyz = raw_records[int(idx)]
        if not source_poly.intersects(surface_poly):
            continue
        cut = source_poly.intersection(surface_poly)
        if cut.area <= 1e-10:
            continue
        rounded_raw_intersections += 1
        pieces = [cut] if cut.geom_type == "Polygon" else list(cut.geoms)
        for piece in pieces:
            if piece.geom_type != "Polygon":
                continue
            for x, y in piece.exterior.coords:
                rounded_min_gap = min(rounded_min_gap, height(tri, x, y) - height(source_xyz, x, y))

result = {
    "b27_fixed_sha256": sha(b27 / "data/fixed_handoff.json"),
    "b26_fixed_sha256": sha(b26 / "data/fixed_handoff.json"),
    "candidate_sha256": sha(root / args.candidate),
    "updated_sha256": sha(root / args.updated),
    "hashes": {"checked": len(hash_checks), "matching": sum(x["match"] for x in hash_checks),
               "failures": [x for x in hash_checks if not x["match"]]},
    "areas": {
        "old_slot": slot.area,
        "local": local.area,
        "local_joining_main": local.intersection(old_main).area,
        "local_outside_old_main_minus_slot": local.difference(old_main.union(slot)).area,
        "new_main": new_main.area,
        "new_main_holes": len(new_main.interiors) if new_main.geom_type == "Polygon" else None,
        "new_inner_union": unary_union([new_main] + others).area,
        "local_intersects_other_inner_areas": [local.intersection(p).area for p in others],
        "local_intersects_root_area": local.intersection(root_geom).area,
        "local_outside_old_inner_original": local.difference(Polygon(inner["original_polygon"])).area,
    },
    "foot_overlaps": foot_overlaps,
    "updated_candidate": {
        "protected_exact": protected_exact,
        "main_geometry_equals_local_union_symmetric_difference_area":
            updated_main_geometry.symmetric_difference(new_main).area,
        "main_area_delta": updated_main_geometry.area - updated_main["area"],
        "inner_union_area_delta": unary_union([updated_main_geometry] + others).area - updated_inner["new_union_area"],
        "stale_proposed_gaps_field": updated_inner.get("proposed_gaps") == inner.get("proposed_gaps"),
        "gap_inventory_area": updated_gap_union.area,
        "gap_inventory_symdiff_expected": updated_gap_union.symmetric_difference(expected_gap).area,
        "gap_inventory_overlap_old_slot": updated_gap_union.intersection(slot).area,
    },
    "surfaces": {
        "count": len(surfaces),
        "all_valid": all(p.is_valid and p.area > 0 for p in surface_polys),
        "area_sum": surface_area_sum,
        "union_area": surface_union.area,
        "overlap_area": surface_area_sum - surface_union.area,
        "uncovered_local_area": local.difference(surface_union).area,
        "outside_local_area": surface_union.difference(local).area,
        "max_normal_thickness_error": max(normal_errors),
        "computed_normal_range": [min(slope_and_normal_thickness(s["bottom_vertices"]) for s in surfaces),
                                  max(slope_and_normal_thickness(s["bottom_vertices"]) for s in surfaces)],
        "max_bottom_vertex_plane_error": max(plane_errors),
    },
    "float32_sheet": {
        "degenerate_triangle_count": len(rounded_degenerate),
        "degenerate_triangle_ids_first20": rounded_degenerate[:20],
        "orientation_signs": sorted(set(1 if x > 0 else -1 if x < 0 else 0
                                        for x in rounded_orientations)),
        "max_faces_per_edge": max(len(v) for v in rounded_edge_to_triangles.values()),
        "boundary_edge_count": len(boundary_edges),
        "boundary_max_distance_to_local_m": rounded_boundary_max_distance,
        "connected_components": connected_components,
        "missing_local_area": local.difference(rounded_union).area,
        "outside_local_area": rounded_union.difference(local).area,
        "overlap_area": sum(p.area for p in rounded_polys) - rounded_union.area,
        "rounded_union_area": rounded_union.area,
        "boundary_vertex_count": len(rounded_boundary_vertices),
        "boundary_vertices_missing_old_main": rounded_boundary_join_missing_old,
        "boundary_vertices_max_bottom_z_error_to_old_main": rounded_boundary_join_max_error,
    },
    "sampled_boundary_joins": {
        "samples": edge_samples,
        "compared": edge_compared,
        "missing_bridge": edge_missing_bridge,
        "missing_old_source_piece": edge_missing_old,
        "maximum_bottom_error": edge_max_bottom_error,
        "sampling_rule": "At most 1m step along all four local-boundary edges; numeric surface planes against B26 old source piece plane+0.25m",
    },
    "raw_source": {
        "original_triangle_count_including_projected_vertical": original_raw_triangle_count,
        "positive_projection_triangle_count": len(raw_records),
        "vertical_or_degenerate_projected_intersections": projected_vertical_intersections,
        "source_ids_intersected": len(source_ids),
        "surface_intersections": raw_intersections,
        "source_projection_missing_local_area": local.difference(raw_source_union).area,
        "hull_upper_projection_missing_local_area": local.difference(hull_source_union).area,
        "min_bottom_clearance": min_gap,
        "max_bottom_clearance_to_layers": max_gap,
        "max_gap_to_any_hull_upper_patch_conservative": max_gap_hull_upper,
        "minimum_witness": negative_witness,
        "float32_surface_intersections": rounded_raw_intersections,
        "float32_min_bottom_clearance": rounded_min_gap,
    },
    "scope": "Frozen B27 numeric bridge, no Blender model or topology/visual acceptance",
}
(run / "data/b27_audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(result, ensure_ascii=False))
ok = (
    result["hashes"]["checked"] == result["hashes"]["matching"]
    and abs(slot.area - proposal["slot_area"]) < 1e-5
    and abs(local.area - proposal["local_area"]) < 1e-5
    and abs(new_main.area - proposal["area_update"]["new_main"]) < 1e-5
    and result["areas"]["new_main_holes"] == 0
    and result["areas"]["local_outside_old_main_minus_slot"] < 1e-5
    and result["areas"]["local_outside_old_inner_original"] < 1e-5
    and max(foot_overlaps.values()) < 1e-5
    and all(protected_exact.values())
    and result["updated_candidate"]["main_geometry_equals_local_union_symmetric_difference_area"] < 1e-5
    and abs(result["updated_candidate"]["main_area_delta"]) < 1e-5
    and abs(result["updated_candidate"]["inner_union_area_delta"]) < 1e-5
    and result["updated_candidate"]["gap_inventory_symdiff_expected"] < 1e-5
    and result["updated_candidate"]["gap_inventory_overlap_old_slot"] < 1e-5
    and result["surfaces"]["all_valid"]
    and result["surfaces"]["uncovered_local_area"] < 1e-4
    and result["surfaces"]["outside_local_area"] < 1e-4
    and result["surfaces"]["overlap_area"] < 1e-4
    and result["surfaces"]["max_normal_thickness_error"] < 1e-5
    and result["float32_sheet"]["degenerate_triangle_count"] == 0
    and len(result["float32_sheet"]["orientation_signs"]) == 1
    and result["float32_sheet"]["max_faces_per_edge"] <= 2
    and result["float32_sheet"]["boundary_max_distance_to_local_m"] < 1e-4
    and result["float32_sheet"]["connected_components"] == 1
    and result["float32_sheet"]["missing_local_area"] < 0.03
    and result["float32_sheet"]["outside_local_area"] < 0.03
    and result["float32_sheet"]["overlap_area"] < 0.03
    and result["float32_sheet"]["boundary_vertices_missing_old_main"] == 0
    and result["float32_sheet"]["boundary_vertices_max_bottom_z_error_to_old_main"] < 1e-4
    and result["sampled_boundary_joins"]["missing_bridge"] == 0
    and result["sampled_boundary_joins"]["missing_old_source_piece"] == 0
    and result["sampled_boundary_joins"]["maximum_bottom_error"] < 1e-4
    and result["raw_source"]["source_projection_missing_local_area"] < 1e-4
    and result["raw_source"]["original_triangle_count_including_projected_vertical"] == 3863
    and result["raw_source"]["hull_upper_projection_missing_local_area"] < 1e-4
    and not result["raw_source"]["vertical_or_degenerate_projected_intersections"]
    and result["raw_source"]["min_bottom_clearance"] > 0
    and result["raw_source"]["float32_min_bottom_clearance"] > 0
)
raise SystemExit(0 if ok else 1)
