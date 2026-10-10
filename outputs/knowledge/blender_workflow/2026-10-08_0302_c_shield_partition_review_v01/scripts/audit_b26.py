#!/usr/bin/env python3
"""Independent, read-only numeric audit of frozen B26 proposal."""

import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union


def project_root():
    for path in Path(__file__).resolve().parents:
        if (path / "AGENTS.md").is_file():
            return path
    raise RuntimeError("Project root not found")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def polygon(spec):
    return Polygon(spec["boundary"], spec.get("holes") or [])


def plane(vertices, xy):
    a, b, c = vertices
    ux, uy, uz = (b[i] - a[i] for i in range(3))
    vx, vy, vz = (c[i] - a[i] for i in range(3))
    den = ux * vy - uy * vx
    if abs(den) < 1e-12:
        raise ValueError("Vertical source triangle")
    dx, dy = xy[0] - a[0], xy[1] - a[1]
    return a[2] + (dx * vy - dy * vx) / den * uz + (ux * dy - uy * dx) / den * vz


root = project_root()
run = Path(__file__).resolve().parents[1]
b26 = root / "outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26"
source_run = root / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23"
fixed = json.loads((b26 / "data/fixed_handoff.json").read_text())
candidate = json.loads((b26 / "data/candidate_proposal_v2.json").read_text())
source_data = json.loads((source_run / "data/source_geometry.json").read_text())

checks = []
for category in ("files", "inputs"):
    for item in fixed[category]:
        path = root / item["path"]
        checks.append({
            "kind": category,
            "path": item["path"],
            "match": path.is_file() and sha256(path) == item["sha256"]
            and ("bytes" not in item or path.stat().st_size == item["bytes"]),
        })

raw = {}
for name in ("hull.upper", "ext.repair_skin.upper"):
    entry = source_data[name]
    raw[name] = []
    for i, tri in enumerate(entry["triangles"]):
        vertices = [entry["vertices"][j] for j in tri["vertex_indices"]]
        footprint = Polygon([v[:2] for v in vertices])
        if footprint.area > 1e-12:
            raw[name].append((i, tri["polygon_index"], footprint, vertices))
raw_lookup = {(name, i): (polygon_index, poly, vertices)
              for name, entries in raw.items()
              for i, polygon_index, poly, vertices in entries}

plate_results = {}
foot_results = []
for group_name, group in candidate["plates"].items():
    original = Polygon(group["original_polygon"])
    parts = [polygon(part["geometry"]) for part in group["parts"]]
    combined = unary_union(parts)
    group_result = {
        "original_area": original.area,
        "union_area": combined.area,
        "reported_union_delta": combined.area - group["new_union_area"],
        "outside_original_area": combined.difference(original).area,
        "overlap_area": sum(p.area for p in parts) - combined.area,
        "holes": sum(len(p.interiors) for p in parts),
        "parts": [],
    }
    for part, part_poly in zip(group["parts"], parts):
        source_piece_polys = []
        piece_results = []
        for piece in part["source_pieces"]:
            spec = piece["source"]
            key = (spec["source_object"], spec["triangle_index"])
            raw_item = raw_lookup.get(key)
            piece_poly = polygon(piece["polygon"])
            source_piece_polys.append(piece_poly)
            if raw_item is None:
                piece_results.append({"missing_raw": key})
                continue
            polygon_index, tri_poly, vertices = raw_item
            samples = list(piece_poly.exterior.coords)[:-1]
            worst_plane_error = max((abs(plane(vertices, xy) -
                                        (piece["plane"][0] * xy[0] + piece["plane"][1] * xy[1] + piece["plane"][2]))
                                     for xy in samples), default=0)
            piece_results.append({
                "raw_polygon_matches": polygon_index == spec["polygon_index"],
                "outside_raw_triangle": piece_poly.difference(tri_poly).area,
                "outside_part": piece_poly.difference(part_poly).area,
                "plane_error": worst_plane_error,
                "area_delta": piece_poly.area - piece["area"],
            })
        source_union = unary_union(source_piece_polys)
        part_result = {
            "id": part["id"],
            "area": part_poly.area,
            "area_delta": part_poly.area - part["area"],
            "valid": part_poly.is_valid,
            "holes": len(part_poly.interiors),
            "source_piece_count": len(piece_results),
            "source_piece_all_raw": all(p.get("raw_polygon_matches", False) for p in piece_results),
            "source_piece_max_outside_raw": max((p.get("outside_raw_triangle", 0) for p in piece_results), default=0),
            "source_piece_max_outside_part": max((p.get("outside_part", 0) for p in piece_results), default=0),
            "source_piece_max_plane_error": max((p.get("plane_error", 0) for p in piece_results), default=0),
            "source_piece_max_area_delta": max((abs(p.get("area_delta", 0)) for p in piece_results), default=0),
            "source_piece_missing_part_area": part_poly.difference(source_union).area,
            "source_piece_overlap_area": sum(p.area for p in source_piece_polys) - source_union.area,
            "foot_count": len(part["feet"]),
        }
        group_result["parts"].append(part_result)
        for foot in part["feet"]:
            foot_poly = Polygon(foot["polygon_xy"])
            spec = foot["source"]
            key = (spec["source_object"], spec["triangle_index"])
            raw_item = raw_lookup.get(key)
            if raw_item is None:
                foot_results.append({"id": foot["id"], "missing_raw": key})
                continue
            polygon_index, tri_poly, vertices = raw_item
            max_higher = 0.0
            intersections = 0
            for entries in raw.values():
                for _, _, other_poly, other_vertices in entries:
                    if not foot_poly.intersects(other_poly):
                        continue
                    intersection = foot_poly.intersection(other_poly)
                    if intersection.area <= 1e-10:
                        continue
                    intersections += 1
                    pieces = [intersection] if intersection.geom_type == "Polygon" else list(intersection.geoms)
                    for clipped in pieces:
                        if clipped.geom_type != "Polygon":
                            continue
                        for xy in clipped.exterior.coords:
                            max_higher = max(max_higher, plane(other_vertices, xy) - plane(vertices, xy))
            lower_error = max(abs(point[2] - plane(vertices, point[:2]) - 0.005)
                              for point in foot["foot_lower_vertices"])
            upper_error = max(abs(point[2] - plane(vertices, point[:2]) - 0.25)
                              for point in foot["upper_interface_vertices"])
            foot_results.append({
                "id": foot["id"],
                "area": foot_poly.area,
                "area_delta": foot_poly.area - foot["area"],
                "outside_plate": foot_poly.difference(part_poly).area,
                "outside_raw_source": foot_poly.difference(tri_poly).area,
                "source_margin": foot_poly.boundary.distance(tri_poly.boundary),
                "source_polygon_matches": polygon_index == spec["polygon_index"],
                "max_other_source_above": max_higher,
                "raw_intersections": intersections,
                "lower_gap_error": lower_error,
                "upper_joint_error": upper_error,
            })
    plate_results[group_name] = group_result

result = {
    "b26_handoff_sha256": sha256(b26 / "data/fixed_handoff.json"),
    "source_geometry_sha256": sha256(source_run / "data/source_geometry.json"),
    "hashes": {"checked": len(checks), "matching": sum(x["match"] for x in checks),
               "failures": [x for x in checks if not x["match"]]},
    "plates": plate_results,
    "feet": foot_results,
    "scope": "Frozen numeric proposal only; no model, Blender reopen, structural or visual acceptance",
}
(run / "data/b26_audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
summary = {
    "hashes": result["hashes"],
    "plate_area": {k: [v["union_area"], v["outside_original_area"], v["overlap_area"], v["holes"]]
                   for k, v in plate_results.items()},
    "parts": [x for v in plate_results.values() for x in v["parts"]],
    "feet_count": len(foot_results),
    "max_foot_outside_plate": max(x.get("outside_plate", 0) for x in foot_results),
    "max_foot_outside_source": max(x.get("outside_raw_source", 0) for x in foot_results),
    "max_higher_source": max(x.get("max_other_source_above", 0) for x in foot_results),
    "max_lower_gap_error": max(x.get("lower_gap_error", 0) for x in foot_results),
}
print(json.dumps(summary, ensure_ascii=False))
ok = (
    result["hashes"]["checked"] == result["hashes"]["matching"]
    and len(foot_results) == 12
    and all(x.get("source_polygon_matches") and x.get("outside_plate", 1) < 1e-6
            and x.get("outside_raw_source", 1) < 1e-6
            and x.get("max_other_source_above", 1) < 1e-5
            and x.get("lower_gap_error", 1) < 1e-6
            and x.get("upper_joint_error", 1) < 1e-6 for x in foot_results)
    and all(v["outside_original_area"] < 1e-6 and v["overlap_area"] < 1e-6
            and abs(v["reported_union_delta"]) < 1e-5
            and all(p["valid"] and abs(p["area_delta"]) < 1e-5
                    and p["source_piece_all_raw"]
                    and p["source_piece_max_outside_raw"] < 1e-5
                    and p["source_piece_max_outside_part"] < 1e-5
                    and p["source_piece_max_plane_error"] < 1e-4 for p in v["parts"])
            for v in plate_results.values())
)
raise SystemExit(0 if ok else 1)
