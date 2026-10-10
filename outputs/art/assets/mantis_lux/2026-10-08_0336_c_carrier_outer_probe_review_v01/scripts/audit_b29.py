#!/usr/bin/env python3
"""Independent read-only review of B29 actual outer.1 topology and full upper interface."""

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree


def root_from_here():
    for p in Path(__file__).resolve().parents:
        if (p / "AGENTS.md").is_file():
            return p
    raise RuntimeError("AGENTS.md not found")


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def poly(t):
    return Polygon([v[:2] for v in t["xyz"]])


def plane_z(t, x, y):
    a, b, c = t["xyz"]
    ux, uy, uz = [b[i] - a[i] for i in range(3)]
    vx, vy, vz = [c[i] - a[i] for i in range(3)]
    den = ux * vy - uy * vx
    if abs(den) < 1e-12:
        return None
    dx, dy = x - a[0], y - a[1]
    return a[2] + (dx * vy - dy * vx) / den * uz + (ux * dy - uy * dx) / den * vz


def as_polygons(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == "Polygon":
        return [geometry]
    if hasattr(geometry, "geoms"):
        return [part for part in geometry.geoms if part.geom_type == "Polygon"]
    return []


def clip_convex_by_gap(points, gap, upper_bound):
    """Clip a convex XY polygon to affine gap <= upper_bound."""
    out = []
    for p, q in zip(points, points[1:] + points[:1]):
        gp = gap(*p) - upper_bound
        gq = gap(*q) - upper_bound
        pin, qin = gp <= 1e-12, gq <= 1e-12
        if pin:
            out.append(p)
        if pin != qin:
            t = gp / (gp - gq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


root = root_from_here()
run = Path(__file__).resolve().parents[1]
b29 = root / "outputs/art/assets/mantis_lux/2026-10-08_0336_outer_shoe_scope_probe_v29"
b28 = root / "outputs/art/assets/mantis_lux/2026-10-08_0305_carrier_checkpoint_base_probe_v28"
data = b29 / "data"
fixed = json.loads((data / "fixed_handoff.json").read_text())
actual = json.loads((data / "actual_geometry.json").read_text())
mapping = json.loads((data / "interface_map.json").read_text())
metrics = json.loads((data / "interface_metrics.json").read_text())
full = json.loads((data / "full_interface_analysis.json").read_text())
protected = json.loads((data / "protected_upper_records.json").read_text())
old_scope = json.loads((b28 / "data/outer_shoe_scope.json").read_text())

hashes = []
for item in fixed["files"]:
    p = root / item["path"]
    hashes.append({"path": item["path"], "match": p.is_file() and sha(p) == item["sha256"]
                   and p.stat().st_size == item["bytes"]})
shoe = actual["B16.core.contact.outer.1"]["evaluated"]
brace = actual["B14.core.brace.0"]["evaluated"]
tris = shoe["triangles"]
lower = [t for t in tris if t["role"] == "lower"]
upper = [t for t in tris if t["role"] == "upper"]
wall = [t for t in tris if t["role"] == "vertical"]
lower_ids = {t["id"] for t in lower}
upper_ids = {t["id"] for t in upper}
wall_ids = {t["id"] for t in wall}
lower_vertex_ids = set(v for t in lower for v in t["v"])
upper_vertex_ids = set(v for t in upper for v in t["v"])
wall_vertex_ids = set(v for t in wall for v in t["v"])
all_upper_records_exact = (
    all(shoe["vertices"][rec["id"]] == rec["world"] for rec in protected["all_upper_vertices"])
    and all(shoe["polygons"][rec["id"]] == rec["vertices"] for rec in protected["all_upper_polygons"])
)

xy_to_upper = {}
for i in upper_vertex_ids:
    xy_to_upper.setdefault(tuple(shoe["vertices"][i][:2]), []).append(i)
pairs = []
for i in sorted(lower_vertex_ids):
    matches = xy_to_upper.get(tuple(shoe["vertices"][i][:2]), [])
    pairs.append((i, matches, shoe["vertices"][matches[0]][2] - shoe["vertices"][i][2]
                  if len(matches) == 1 else None))

def perimeter(triangles):
    counter = Counter()
    for t in triangles:
        v = t["v"]
        for j in range(3):
            counter[tuple(sorted((v[j], v[(j + 1) % 3])))] += 1
    return {edge for edge, n in counter.items() if n == 1}, max(counter.values())


lower_boundary, lower_max_incidence = perimeter(lower)
upper_boundary, upper_max_incidence = perimeter(upper)
old_lower_xyz = {tuple(sorted(tuple(p) for p in t["xyz"])) for t in old_scope["actual_a4_downward_triangles"]}
new_lower_xyz = {tuple(sorted(tuple(p) for p in t["xyz"])) for t in lower}

lower_polys = [poly(t) for t in lower]
upper_polys = [poly(t) for t in upper]
lower_union = unary_union(lower_polys)
upper_union = unary_union(upper_polys)
lower_tree = STRtree(lower_polys)
thickness_intersections = 0
min_thickness = math.inf
max_thickness = -math.inf
thickness_area = 0.0
for top_t, top_poly in zip(upper, upper_polys):
    for idx in lower_tree.query(top_poly):
        bottom_t, bottom_poly = lower[int(idx)], lower_polys[int(idx)]
        cut = top_poly.intersection(bottom_poly)
        for piece in as_polygons(cut):
            if piece.area <= 1e-12:
                continue
            thickness_intersections += 1
            thickness_area += piece.area
            for x, y in piece.exterior.coords:
                thickness = plane_z(top_t, x, y) - plane_z(bottom_t, x, y)
                min_thickness = min(min_thickness, thickness)
                max_thickness = max(max_thickness, thickness)

brace_lower = [t for t in brace["triangles"] if t["role"] == "lower" and poly(t).area > 1e-12]
brace_polys = [poly(t) for t in brace_lower]
brace_tree = STRtree(brace_polys)
overlay_geoms = []
overlay_areas = 0.0
contact_area = 0.0
gap_min, gap_max = math.inf, -math.inf
brace_ids = set()
shoe_contact_ids = set()
for top_t, top_poly in zip(upper, upper_polys):
    for idx in brace_tree.query(top_poly):
        brace_t, brace_poly = brace_lower[int(idx)], brace_polys[int(idx)]
        cut = top_poly.intersection(brace_poly)
        for piece in as_polygons(cut):
            if piece.area <= 1e-12:
                continue
            brace_ids.add(brace_t["id"])
            overlay_geoms.append(piece)
            overlay_areas += piece.area
            def gap(x, y):
                return plane_z(brace_t, x, y) - plane_z(top_t, x, y)
            vertices = list(piece.exterior.coords)[:-1]
            values = [gap(x, y) for x, y in vertices]
            gap_min = min(gap_min, *values)
            gap_max = max(gap_max, *values)
            within_upper = clip_convex_by_gap(vertices, gap, 0.02)
            if len(within_upper) >= 3:
                # All actual gaps are positive, so the lower -0.02 bound does not clip.
                clipped_area = Polygon(within_upper).area
                contact_area += clipped_area
                if clipped_area > 1e-12:
                    shoe_contact_ids.add(top_t["id"])
overlay_union = unary_union(overlay_geoms)

result = {
    "b29_fixed_sha256": sha(data / "fixed_handoff.json"),
    "files_checked": len(hashes), "files_matching": sum(x["match"] for x in hashes),
    "hash_failures": [x for x in hashes if not x["match"]],
    "scene_snapshot_exact": json.loads((data / "scene_snapshot_before.json").read_text()) ==
                            json.loads((data / "scene_snapshot_after.json").read_text()),
    "shoe": {
        "vertices": len(shoe["vertices"]), "triangles": len(tris),
        "lower_ids_exact": lower_ids == set(range(164)),
        "upper_ids_exact": upper_ids == set(range(164, 328)),
        "wall_ids_exact": wall_ids == set(range(328, 396)),
        "lower_vertex_ids_exact": lower_vertex_ids == set(range(100)),
        "upper_vertex_ids_exact": upper_vertex_ids == set(range(100, 200)),
        "lower_upper_vertex_disjoint": not lower_vertex_ids & upper_vertex_ids,
        "wall_vertices_only_lower_or_upper": wall_vertex_ids <= lower_vertex_ids | upper_vertex_ids,
        "lower_perimeter_count": len(lower_boundary),
        "upper_perimeter_count": len(upper_boundary),
        "lower_max_edge_incidence": lower_max_incidence,
        "upper_max_edge_incidence": upper_max_incidence,
        "same_xy_unique_pairs": sum(len(x[1]) == 1 for x in pairs),
        "vertex_thickness_range": [min(x[2] for x in pairs), max(x[2] for x in pairs)],
        "protected_upper_records_exact": all_upper_records_exact,
        "lower_faces_match_B28_xyz": old_lower_xyz == new_lower_xyz,
        "lower_footprint_area": lower_union.area,
        "upper_footprint_area": upper_union.area,
        "upper_lower_footprint_symdiff": upper_union.symmetric_difference(lower_union).area,
        "lower_projected_overlap_area": sum(p.area for p in lower_polys) - lower_union.area,
        "upper_projected_overlap_area": sum(p.area for p in upper_polys) - upper_union.area,
        "thickness_intersection_count": thickness_intersections,
        "thickness_overlap_area": thickness_area,
        "full_vertical_thickness_range": [min_thickness, max_thickness],
    },
    "brace_upper_interface": {
        "overlay_pair_count": len(overlay_geoms),
        "brace_triangle_count": len(brace_ids),
        "overlay_sum_area": overlay_areas,
        "overlay_union_area": overlay_union.area,
        "overlay_overlap_area": overlay_areas - overlay_union.area,
        "top_uncovered_area": upper_union.difference(overlay_union).area,
        "gap_range": [gap_min, gap_max],
        "contact_within_0_02_area": contact_area,
        "free_gap_over_0_02_area": overlay_union.area - contact_area,
        "contact_top_triangle_count": len(shoe_contact_ids),
    },
    "scope": "B29 frozen extraction arithmetic only; no C Blender reopen, model edit or future shoe acceptance",
}
(run / "data/b29_audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(result, ensure_ascii=False))
ok = (
    result["files_checked"] == result["files_matching"]
    and result["scene_snapshot_exact"]
    and result["shoe"]["lower_ids_exact"] and result["shoe"]["upper_ids_exact"]
    and result["shoe"]["wall_ids_exact"] and result["shoe"]["lower_vertex_ids_exact"]
    and result["shoe"]["upper_vertex_ids_exact"] and result["shoe"]["lower_upper_vertex_disjoint"]
    and result["shoe"]["wall_vertices_only_lower_or_upper"]
    and result["shoe"]["lower_perimeter_count"] == 34 and result["shoe"]["upper_perimeter_count"] == 34
    and result["shoe"]["same_xy_unique_pairs"] == 100
    and result["shoe"]["protected_upper_records_exact"] and result["shoe"]["lower_faces_match_B28_xyz"]
    and result["shoe"]["upper_lower_footprint_symdiff"] < 1e-6
    and result["shoe"]["full_vertical_thickness_range"][0] > 0
    and result["brace_upper_interface"]["top_uncovered_area"] < 1e-6
    and result["brace_upper_interface"]["overlay_overlap_area"] < 1e-6
    and result["brace_upper_interface"]["gap_range"][0] > 0
    and abs(contact_area - 70.85023089889658) < 1e-5
)
raise SystemExit(0 if ok else 1)
