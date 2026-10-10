#!/usr/bin/env python3
"""Read-only independent checks of the frozen P04 shield source proposal."""

import hashlib
import json
import math
from pathlib import Path

from shapely import set_precision
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union


def root_from_here():
    for p in Path(__file__).resolve().parents:
        if (p / "AGENTS.md").is_file():
            return p
    raise RuntimeError("AGENTS.md not found")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def plane_z(vertices, x, y):
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = vertices
    den = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
    if abs(den) < 1e-10:
        return None
    u = ((x - x0) * (y2 - y0) - (y - y0) * (x2 - x0)) / den
    v = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / den
    return z0 + u * (z1 - z0) + v * (z2 - z0)


def normal_z(vertices):
    a, b, c = vertices
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


root = root_from_here()
batch = root / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23"
data = batch / "data"
out = Path(__file__).resolve().parents[1] / "data/audit.json"
load = lambda name: json.loads((data / name).read_text())
handoff = load("fixed_handoff.json")
proposal = load("numeric_support_proposal_v4.json")
assessment = load("proposal_assessment.json")
geometry = load("source_geometry.json")
source_probe = load("source_probe.json")

file_checks = []
for item in handoff["files"]:
    p = root / item["path"]
    actual = sha(p) if p.is_file() else None
    file_checks.append({"path": item["path"], "match": actual == item["sha256"] and (p.stat().st_size if p.is_file() else None) == item["bytes"]})
binding_checks = []
for name, item in handoff["source_bindings"].items():
    p = root / item["path"]
    actual = sha(p) if p.is_file() else None
    binding_checks.append({"name": name, "path": item["path"], "match": actual == item["sha256"]})
revision = handoff["v20_metadata_revision"]
revision_match = sha(root / revision["path"]) == revision["sha256"]

source = {}
for object_name in ("hull.upper", "ext.repair_skin.upper"):
    item = geometry[object_name]
    tris = []
    for i, triangle in enumerate(item["triangles"]):
        xyz = [item["vertices"][j] for j in triangle["vertex_indices"]]
        poly = Polygon([v[:2] for v in xyz])
        if poly.area > 1e-12:
            tris.append((i, triangle["polygon_index"], xyz, poly))
    source[object_name] = tris

def source_height(xy):
    p = Point(xy)
    hits = []
    for name, triangles in source.items():
        for i, polygon_index, xyz, poly in triangles:
            if poly.buffer(1e-8).covers(p):
                z = plane_z(xyz, *xy)
                if z is not None:
                    hits.append((z, name, i, polygon_index))
    return max(hits) if hits else None


plates = {}
all_supports = []
for name, prop in proposal["plates"].items():
    domain = Polygon(prop["nominal_polygon"])
    suffix = "root" if "root" in name else "inner"
    visible = load(f"visible_domains_v4_{suffix}.json")
    visible_polygons = [Polygon(piece["polygon_xy"], piece.get("holes_xy") or []) for piece in visible]
    visible_union = unary_union(visible_polygons)
    snapped_domain = set_precision(domain, 1e-7)
    snapped_visible = unary_union([set_precision(poly, 1e-7) for poly in visible_polygons])
    observed_samples = source_probe[name]["samples"]
    conflict = assessment["plates"][name]["worst_boundary_conflict"]
    edge = conflict["query"]
    witness = conflict["actual_source_obstacle_witness"]
    edge_highest = source_height(edge["xy"])
    witness_highest = source_height(witness["source_xy"])
    witness_triangle = next(row for row in source[witness["source_object"]] if row[0] == witness["source_triangle"])
    witness_triangle_contains_point = witness_triangle[3].buffer(1e-8).covers(Point(witness["source_xy"]))
    witness_triangle_height = plane_z(witness_triangle[2], *witness["source_xy"])
    distance = math.dist(edge["xy"], witness["source_xy"])
    bound = witness["source_z"] - proposal["slope_limit"] * distance + proposal["proposed_base_clearance_m"]
    conservative_gap = bound - edge["observed_highest_z"]
    supports = []
    for foot in prop["chosen_supports"]:
        foot_poly = Polygon(foot["footprint_xy"])
        src = foot["source"]
        source_tri = next(row for row in source[src["source_object"]] if row[0] == src["triangle_index"])
        src_poly = source_tri[3]
        src_xyz = source_tri[2]
        above = 0.0
        intersected = 0
        for triangles in source.values():
            for _, _, xyz, tri_poly in triangles:
                if not foot_poly.intersects(tri_poly):
                    continue
                inter = foot_poly.intersection(tri_poly)
                if inter.area <= 1e-10:
                    continue
                intersected += 1
                polys = [inter] if inter.geom_type == "Polygon" else list(inter.geoms)
                for piece in polys:
                    if piece.geom_type != "Polygon":
                        continue
                    for x, y in piece.exterior.coords:
                        z_other = plane_z(xyz, x, y)
                        z_foot = plane_z(src_xyz, x, y)
                        if z_other is not None and z_foot is not None:
                            above = max(above, z_other - z_foot)
        record = {
            "id": foot["region"],
            "area": foot_poly.area,
            "outside_nominal_area": foot_poly.difference(domain).area,
            "outside_claimed_source_triangle_area": foot_poly.difference(src_poly).area,
            "claimed_source_triangle_margin": foot_poly.boundary.distance(src_poly.boundary),
            "other_upper_triangles_intersected": intersected,
            "max_other_source_above_claimed_plane": above,
            "claimed_source_polygon_matches_raw": source_tri[1] == src["polygon_index"],
            "claimed_source_raw_normal_z_sign": 1 if normal_z(src_xyz) > 0 else -1,
        }
        supports.append(record)
        all_supports.append(record)
    plates[name] = {
        "nominal_area": domain.area,
        "nominal_area_matches_report": abs(domain.area - prop["nominal_area"]) < 1e-6,
        "rounded_visible_pieces": len(visible_polygons),
        "rounded_visible_missing_area": domain.difference(visible_union).area,
        "rounded_visible_outside_area": visible_union.difference(domain).area,
        "rounded_visible_piece_sum_minus_union_area": sum(p.area for p in visible_polygons) - visible_union.area,
        "snapped_visible_missing_area": snapped_domain.difference(snapped_visible).area,
        "snapped_visible_outside_area": snapped_visible.difference(snapped_domain).area,
        "raw_probe_samples": len(observed_samples),
        "raw_probe_sample_hits": sum(bool(s["all_hits"]) for s in observed_samples),
        "edge_actual_source_highest": edge_highest,
        "witness_actual_source_highest": witness_highest,
        "witness_claimed_source_triangle_contains_point": witness_triangle_contains_point,
        "witness_claimed_source_triangle_height": witness_triangle_height,
        "witness_claimed_source_polygon_matches_raw": witness_triangle[1] == witness["source_polygon"],
        "witness_distance": distance,
        "required_bottom_from_witness": bound,
        "minimum_edge_gap_from_witness": conservative_gap,
        "author_reported_edge_gap": edge["bottom_clearance"],
        "edge_in_nominal": domain.buffer(1e-7).covers(Point(edge["xy"])),
        "witness_in_nominal": domain.buffer(1e-7).covers(Point(witness["source_xy"])),
        "foot_checks": supports,
        "two_path_second_support_distance_m": assessment["plates"][name]["two_path_sample_max_second_distance_m"],
        "span_status": assessment["plates"][name]["span_status"],
    }

result = {
    "handoff_sha256": sha(data / "fixed_handoff.json"),
    "listed_files": len(file_checks),
    "listed_files_matching": sum(x["match"] for x in file_checks),
    "source_bindings": len(binding_checks),
    "source_bindings_matching": sum(x["match"] for x in binding_checks),
    "v20_metadata_revision_matches": revision_match,
    "model_created_or_modified": handoff["model_created_or_modified"],
    "plates": plates,
    "scope": "Frozen JSON/raw source geometry audit; no C Blender reopen, no new model or visual acceptance",
}
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({
    "files": [result["listed_files_matching"], result["listed_files"]],
    "bindings": [result["source_bindings_matching"], result["source_bindings"]],
    "gaps": {name: round(item["minimum_edge_gap_from_witness"], 6) for name, item in plates.items()},
    "feet": len(all_supports),
    "max_foot_outside_source_area": max(x["outside_claimed_source_triangle_area"] for x in all_supports),
    "max_higher_source": max(x["max_other_source_above_claimed_plane"] for x in all_supports),
}, ensure_ascii=False))
pass_all = (
    result["listed_files_matching"] == result["listed_files"]
    and result["source_bindings_matching"] == result["source_bindings"]
    and revision_match
    and result["model_created_or_modified"] is False
    and len(all_supports) == 8
    and all(x["outside_nominal_area"] < 1e-6 and x["outside_claimed_source_triangle_area"] < 1e-6 and x["max_other_source_above_claimed_plane"] < 1e-6 and x["claimed_source_polygon_matches_raw"] for x in all_supports)
    and all(item["nominal_area_matches_report"] and item["edge_in_nominal"] and item["witness_in_nominal"] for item in plates.values())
    and all(item["witness_claimed_source_triangle_contains_point"] and item["witness_claimed_source_polygon_matches_raw"] for item in plates.values())
    and abs(plates["B14.shield.root.1"]["minimum_edge_gap_from_witness"] - 10.114369) < 1e-4
    and abs(plates["B14.shield.inner.1"]["minimum_edge_gap_from_witness"] - 54.407600) < 1e-4
)
raise SystemExit(0 if pass_all else 1)
