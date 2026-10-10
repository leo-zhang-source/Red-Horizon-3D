"""Independent read-only audit of B30's frozen failure point and raw source geometry."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from shapely import set_precision
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points

HERE = Path(__file__).resolve().parent.parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
B30 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0354_shield_final_correction_v30"
HANDOFF = B30 / "data/fixed_handoff.json"
SOURCE = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json"
PROPOSAL = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json"
BRIDGE = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json"
PARAMS = B30 / "data/parameters.json"
FAILURE = B30 / "data/failure_diagnosis.json"
ORIGINAL = B30 / "data/original_plane_diagnosis.json"
COMPILE = B30 / "scripts/compile_mesh.py"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def plane(vertices: list[list[float]]) -> list[float]:
    a, b, c = vertices
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    assert abs(n[2]) > 1e-12
    return [-n[0] / n[2], -n[1] / n[2], sum(n[i] * a[i] for i in range(3)) / n[2]]


def height(coeff: list[float], xy: tuple[float, float]) -> float:
    return coeff[0] * xy[0] + coeff[1] * xy[1] + coeff[2]


def poly(record: dict) -> Polygon:
    return Polygon(record["boundary"], record.get("holes", []))


def ray_inside(ring: list, xy: tuple[float, float]) -> bool:
    """Independent even-odd test for a point not exactly on a boundary."""
    x, y = xy
    result = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > y) != (b[1] > y):
            crossing_x = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x < crossing_x:
                result = not result
    return result


def closest_ring_segment(ring: list, xy: tuple[float, float]) -> dict:
    best = None
    for index, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        vx, vy = b[0] - a[0], b[1] - a[1]
        length2 = vx * vx + vy * vy
        if length2 == 0:
            continue
        t = max(0.0, min(1.0, ((xy[0] - a[0]) * vx + (xy[1] - a[1]) * vy) / length2))
        q = [a[0] + t * vx, a[1] + t * vy]
        distance = math.hypot(xy[0] - q[0], xy[1] - q[1])
        item = {"index": index, "start": a, "end": b, "fraction": t, "nearest": q, "distance_m": distance, "oriented_cross_m2": vx * (xy[1] - a[1]) - vy * (xy[0] - a[0])}
        if best is None or distance < best["distance_m"]:
            best = item
    assert best is not None
    return best


def main() -> None:
    packet = json.loads(HANDOFF.read_text())
    packet_digest = sha(HANDOFF)
    assert packet_digest == "9ca5a508b2675bff832d3658e6f8b73638118ea7288eca29687722c9cabc49d2"
    mismatches = []
    for kind in ("files", "inputs"):
        for item in packet[kind]:
            path = ROOT / item["path"]
            if not path.is_file() or sha(path) != item["sha256"]:
                mismatches.append({"kind": kind, "path": item["path"]})
    assert not mismatches, mismatches
    assert len(packet["files"]) == 35 and len(packet["inputs"]) == 20
    assert not (B30 / "data/compiled_mesh.json").exists()
    assert not (B30 / "workfiles/candidate_final.blend").exists()

    failure = json.loads(FAILURE.read_text())
    original = json.loads(ORIGINAL.read_text())
    params = json.loads(PARAMS.read_text())
    xy = tuple(original["failed_xy"])
    assert xy == tuple(failure["xy"])
    point = Point(*xy)
    grid = params["xy_grid_m"]
    lattice = [xy[0] / grid, xy[1] / grid]
    assert all(abs(v - round(v)) < 1e-8 for v in lattice)

    hull = json.loads(SOURCE.read_text())["hull.upper"]
    raw = {}
    for tid in (1096, 1093):
        tri = hull["triangles"][tid]
        xyz = [hull["vertices"][i] for i in tri["vertex_indices"]]
        coeff = plane(xyz)
        footprint = Polygon([v[:2] for v in xyz])
        raw[tid] = {
            "vertex_indices": tri["vertex_indices"],
            "polygon_index": tri["polygon_index"],
            "vertices": xyz,
            "plane": coeff,
            "point_inside_or_on": footprint.covers(point),
            "point_distance_m": footprint.distance(point),
            "point_to_edge_m": footprint.boundary.distance(point),
            "source_height_at_failed_xy_m": height(coeff, xy),
        }
    common = [v for v in raw[1096]["vertices"] if v in raw[1093]["vertices"]]
    assert len(common) == 2
    common_diffs = [height(raw[1096]["plane"], tuple(v[:2])) - height(raw[1093]["plane"], tuple(v[:2])) for v in common]
    common_mid = tuple((common[0][i] + common[1][i]) / 2 for i in range(2))
    common_mid_diff = height(raw[1096]["plane"], common_mid) - height(raw[1093]["plane"], common_mid)
    assert max(abs(v) for v in common_diffs) < 1e-10
    assert abs(common_mid_diff) < 1e-10
    assert raw[1096]["point_inside_or_on"] and not raw[1093]["point_inside_or_on"]
    assert raw[1093]["point_distance_m"] > 2

    root = json.loads(PROPOSAL.read_text())["plates"]["B14.shield.root.1"]["parts"][0]
    assert root["id"] == "B26.root.1"
    approved = poly(root["geometry"])
    rounded = set_precision(approved, grid)
    ring = root["geometry"]["boundary"][:-1] if root["geometry"]["boundary"][0] == root["geometry"]["boundary"][-1] else root["geometry"]["boundary"]
    ray_result = ray_inside(ring, xy) and not any(ray_inside(hole[:-1] if hole[0] == hole[-1] else hole, xy) for hole in root["geometry"].get("holes", []))
    closest_segment = closest_ring_segment(ring, xy)
    assert ray_result == approved.covers(point)
    assert abs(closest_segment["distance_m"] - approved.boundary.distance(point)) < 1e-9
    near_xy = nearest_points(point, approved.boundary)[1]
    nearest = (near_xy.x, near_xy.y)
    source_pieces = root["source_pieces"]
    source_shapes = [poly(rec["polygon"]) for rec in source_pieces]
    assert all(shape.is_valid and shape.area > 0 for shape in source_shapes)
    source_heights = [height(rec["plane"], xy) + 0.25 for rec in source_pieces]
    matching_pairs = [[i, j] for i in range(len(source_heights)) for j in range(i + 1, len(source_heights)) if abs(abs(source_heights[i] - source_heights[j]) - failure["failed_spread_m"]) < 1e-10]
    assert matching_pairs == [[48, 49]]
    pieces = {}
    for index in (49, 48):
        rec = source_pieces[index]
        shape = poly(rec["polygon"])
        coeff = list(rec["plane"])
        pieces[index] = {
            "source": rec["source"],
            "point_inside_or_on": shape.covers(point),
            "point_distance_m": shape.distance(point),
            "snapped_piece_covers_point": set_precision(shape, grid).covers(point),
            "source_height_at_failed_xy_m": height(coeff, xy),
            "bottom_height_at_failed_xy_m": height(coeff, xy) + 0.25,
            "source_height_change_from_contour_m": height(coeff, xy) - height(coeff, nearest),
        }
        assert rec["source"]["triangle_index"] == (1096 if index == 49 else 1093)
        assert max(abs(coeff[i] - raw[rec["source"]["triangle_index"]]["plane"][i]) for i in range(3)) < 1e-9
    all_piece_covers = [i for i, rec in enumerate(source_pieces) if poly(rec["polygon"]).covers(point)]
    all_snapped_piece_covers = [i for i, rec in enumerate(source_pieces) if set_precision(poly(rec["polygon"]), grid).covers(point)]
    bridge = poly({"boundary": json.loads(BRIDGE.read_text())["local_boundary"]})
    spread = abs(pieces[48]["bottom_height_at_failed_xy_m"] - pieces[49]["bottom_height_at_failed_xy_m"])
    assert abs(spread - failure["failed_spread_m"]) < 1e-10
    distance_to_contour = approved.boundary.distance(point)
    assert abs(distance_to_contour - original["distance_to_original_outer_m"]) < 1e-9
    assert abs(pieces[49]["source_height_change_from_contour_m"] - original["original_source_planes"][0]["height_change_from_nearest_point_to_failed_point_m"]) < 1e-9

    compiler = COMPILE.read_text().splitlines()
    selection_lines = {str(i): line.strip() for i, line in enumerate(compiler, 1) if "si=max(covers" in line or "nodes[q].append(si)" in line or "assert spread<=" in line or "if not covers:outside_by_cell" in line}
    assert len(selection_lines) == 4
    out = {
        "scope": "frozen input arithmetic and static code reading only; compiler/builder not executed; no candidate or model review",
        "handoff_sha256": packet_digest,
        "files_checked": len(packet["files"]),
        "inputs_checked": len(packet["inputs"]),
        "hash_mismatches": mismatches,
        "compiled_mesh_exists": False,
        "candidate_exists": False,
        "failed_xy": xy,
        "xy_grid_m": grid,
        "lattice_coordinates": lattice,
        "raw_triangles": raw,
        "exact_common_raw_vertices": common,
        "plane_height_difference_at_common_vertices_m": common_diffs,
        "plane_height_difference_at_common_midpoint_m": common_mid_diff,
        "approved_root": {
            "contains_failed_xy": approved.covers(point),
            "independent_ray_contains_failed_xy": ray_result,
            "distance_to_contour_m": distance_to_contour,
            "nearest_contour_xy": nearest,
            "independent_closest_contour_segment": closest_segment,
            "snapped_root_contains_failed_xy": rounded.covers(point),
            "snapped_root_boundary_distance_m": rounded.boundary.distance(point),
            "all_original_piece_covers": all_piece_covers,
            "all_individually_snapped_piece_covers": all_snapped_piece_covers,
        },
        "pieces": pieces,
        "root_source_piece_count": len(source_pieces),
        "root_source_pieces_all_valid_positive_area": True,
        "unique_source_plane_pair_matching_reported_spread": matching_pairs,
        "bridge_distance_m": bridge.distance(point),
        "extrapolated_bottom_height_spread_m": spread,
        "spread_over_position_tolerance": spread / params["position_tolerance_m"],
        "spread_over_contour_height_change": spread / abs(pieces[49]["source_height_change_from_contour_m"]),
        "static_compiler_selection_lines": selection_lines,
    }
    (HERE / "data/audit.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: out[k] for k in ("files_checked", "inputs_checked", "failed_xy", "exact_common_raw_vertices", "plane_height_difference_at_common_vertices_m", "plane_height_difference_at_common_midpoint_m", "approved_root", "pieces", "root_source_piece_count", "unique_source_plane_pair_matching_reported_spread", "bridge_distance_m", "extrapolated_bottom_height_spread_m", "spread_over_position_tolerance", "spread_over_contour_height_change", "static_compiler_selection_lines")}, indent=2))


if __name__ == "__main__":
    main()
