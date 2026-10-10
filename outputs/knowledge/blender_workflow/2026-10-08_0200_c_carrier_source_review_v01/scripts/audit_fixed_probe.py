#!/usr/bin/env python3
"""Independent read-only audit of B22's frozen JSON and polygon evidence."""

import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union


def root_from_here():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("Project root not found")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


root = root_from_here()
batch = root / "outputs/art/assets/mantis_lux/2026-10-08_0132_carrier_source_probe_v22"
data = batch / "data"
out = Path(__file__).resolve().parents[1] / "data/audit.json"
load = lambda name: json.loads((data / name).read_text())
handoff = load("fixed_handoff.json")
probe = load("probe_result.json")
precision = load("precision_result.json")
samples = load("precision_samples.json")
pieces = load("source_pieces.json")
backing = load("backing_interface.json")
geometry = load("source_geometry.json")
scene_before = load("scene_before.json")
scene_after = load("scene_after.json")

hash_checks = []
for name, expected in handoff["files"].items():
    path = batch / name
    actual = sha(path) if path.is_file() else None
    hash_checks.append({"path": str(path.relative_to(root)), "match": actual == expected, "actual": actual})
input_file = root / "outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18/workfiles/core_contact_a4.blend"
input_sha = sha(input_file)

domain = [Polygon(cell) for cell in probe["nominal_footprint"]["cells"]]
cell_checks = []
for i, cell in enumerate(domain):
    clip = [Polygon(piece["polygon"]) for piece in pieces if piece["cell"] == i]
    union = unary_union(clip)
    backing_clip = [Polygon(piece["polygon"]) for piece in backing if piece["cell"] == i]
    backing_union = unary_union(backing_clip)
    cell_checks.append({
        "cell": i,
        "domain_area": cell.area,
        "source_symmetric_difference_area": cell.symmetric_difference(union).area,
        "source_positive_overlap_area": max(0.0, sum(p.area for p in clip) - union.area),
        "backing_symmetric_difference_area": cell.symmetric_difference(backing_union).area,
        "backing_positive_overlap_area": max(0.0, sum(p.area for p in backing_clip) - backing_union.area),
    })
min_thickness = min(239.0 - (z + 0.005) for piece in pieces for z in piece["heights"])
nominal_union = unary_union(domain)
carrier = geometry["geometries"]["B16.core.contact.carrier.05"]
carrier_projected = []
for triangle in carrier["triangles"]:
    poly = Polygon([carrier["vertices"][j][:2] for j in triangle["v"]])
    if poly.area > 1e-12:
        carrier_projected.append(poly)
actual_union = unary_union(carrier_projected)

mode_names = ["world_long_down", "world_short_down", "local_short_down", "world_near_up", "local_near_up"]
mode_checks = {}
original_reproduced = 0
hit_sources_all_match = True
for mode in mode_names:
    errors = []
    failures = 0
    missing = 0
    for row in samples:
        q = row["queries"][mode]
        if q["hit_triangle"] is None:
            missing += 1
            continue
        expected = max(h["z"] for h in row["original_source_hits"])
        error = q["hit_world"][2] - expected
        errors.append(error)
        failures += abs(error) > 0.0001
        hit_sources_all_match &= q["hit_triangle"] in [h["triangle"] for h in row["original_source_hits"]]
        if mode == "world_long_down" and q["hit_world"][2] == row["original_long_ray_z"]:
            original_reproduced += 1
    mode_checks[mode] = {
        "hits": len(errors),
        "missing": missing,
        "failed_0_0001": failures,
        "max_abs_error": max(map(abs, errors)),
    }

result = {
    "fixed_handoff_sha256": sha(data / "fixed_handoff.json"),
    "fixed_files_checked": len(hash_checks),
    "fixed_files_matching": sum(x["match"] for x in hash_checks),
    "input_candidate_sha256": input_sha,
    "input_candidate_matches_handoff": input_sha == handoff["input_candidate_sha256"],
    "scene_before_after_equal": scene_before == scene_after,
    "original_failed_flag_preserved": probe["source_feasible"] is False and probe["criteria"]["ray_algebraic_agreement"] is False,
    "nominal_area": sum(x.area for x in domain),
    "cells": cell_checks,
    "minimum_proposed_thickness_from_clips": min_thickness,
    "actual_carrier_projected_area": actual_union.area,
    "actual_outside_nominal_area": actual_union.difference(nominal_union).area,
    "nominal_missing_from_actual_area": nominal_union.difference(actual_union).area,
    "precision_sample_count": len(samples),
    "original_long_ray_exact_reproduction_count": original_reproduced,
    "all_query_hit_ids_in_original_sources": hit_sources_all_match,
    "precision_modes": mode_checks,
    "scope": "Read-only JSON polygon and precision audit; no independent Blender reopen or model acceptance",
}
out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({
    "fixed_files": [result["fixed_files_matching"], result["fixed_files_checked"]],
    "scene_equal": result["scene_before_after_equal"],
    "max_source_gap_area": max(x["source_symmetric_difference_area"] for x in cell_checks),
    "max_backing_gap_area": max(x["backing_symmetric_difference_area"] for x in cell_checks),
    "original_long_reproduced": original_reproduced,
    "modes_failed": {k: v["failed_0_0001"] for k, v in mode_checks.items()},
}, ensure_ascii=False))
pass_all = (
    result["fixed_files_matching"] == result["fixed_files_checked"]
    and result["input_candidate_matches_handoff"]
    and result["scene_before_after_equal"]
    and result["original_failed_flag_preserved"]
    and max(x["source_symmetric_difference_area"] for x in cell_checks) < 1e-7
    and max(x["source_positive_overlap_area"] for x in cell_checks) < 1e-7
    and max(x["backing_symmetric_difference_area"] for x in cell_checks) < 1e-7
    and min_thickness > 0
    and abs(actual_union.area - 359.026669212446) < 1e-6
    and abs(result["actual_outside_nominal_area"] - 0.009395747543) < 1e-6
    and abs(result["nominal_missing_from_actual_area"] - 0.007602855728) < 1e-6
    and len(samples) == original_reproduced == 648
    and hit_sources_all_match
    and mode_checks["world_long_down"]["failed_0_0001"] == 25
    and all(mode_checks[x]["failed_0_0001"] == 0 for x in mode_names[1:])
)
raise SystemExit(0 if pass_all else 1)
