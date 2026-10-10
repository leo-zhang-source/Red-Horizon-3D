#!/usr/bin/env python3
"""Read-only result ledger comparison. It does not run geometry or import B code."""

import hashlib
import json
from fractions import Fraction
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B49 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2122_main_neutral_preflight_v49"


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


mine_path = RUN / "data/independent_result.json"
author_path = B49 / "data/neutral_result.json"
supervisor_path = RUN / "data/independent_supervisor_result_r2.json"
integrity_path = RUN / "data/independent_input_integrity_r2.json"
mine, author, supervisor, integrity = map(read, (mine_path, author_path, supervisor_path, integrity_path))
mismatches = []


def compare(label, mine_value, author_value):
    if mine_value != author_value:
        mismatches.append({"field": label, "C": mine_value, "B49": author_value})


compare("mesh_count", len(mine["mesh_checks"]), len(author["mesh_checks"]))
compare("coordinate_count", len(mine["coordinate_checks"]), len(author["coordinate_checks"]))
compare("possible_pairs", mine["total_possible_pairs"], sum(r["visited_pairs"] for r in author["mesh_checks"]))
compare("aabb_separated", mine["total_aabb_separated"], sum(r["aabb_separated"] for r in author["mesh_checks"]))
compare("narrow_pairs", mine["total_narrow_pairs"], author["global_narrow_pairs"])
compare("input_triangles", mine["global_cells_used"], sum(r["triangle_count"] for r in author["mesh_checks"]))

author_meshes = {(r["dataset"], r["object"]): r for r in author["mesh_checks"]}
my_meshes = {(r["dataset"], r["object"]): r for r in mine["mesh_checks"]}
compare("mesh_keys", sorted(my_meshes), sorted(author_meshes))
keys = ("vertex_count", "triangle_count", "edge_count", "component_count", "possible_pairs",
        "aabb_separated", "narrow_pairs", "disjoint", "legal_shared_edge", "legal_shared_vertex")
for key in sorted(my_meshes.keys() & author_meshes.keys()):
    m, a = my_meshes[key], author_meshes[key]
    for field in keys:
        compare(f"{key}:{field}", m[field], a[field])
    compare(f"{key}:visited_pairs", m["possible_pairs"], a["visited_pairs"])
    compare(f"{key}:components", len(m["components"]), len(a["components"]))
    for i, (mc, ac) in enumerate(zip(m["components"], a["components"])):
        for field in ("first_triangle", "face_count"):
            compare(f"{key}:component_{i}:{field}", mc[field], ac[field])
        compare(f"{key}:component_{i}:oriented_volume6",
                Fraction(mc["oriented_volume6"]), Fraction(ac["oriented_volume6"]))

author_coordinates = {r["object"]: r for r in author["coordinate_checks"]}
my_coordinates = {r["object"]: r for r in mine["coordinate_checks"]}
compare("coordinate_keys", sorted(my_coordinates), sorted(author_coordinates))
for key in sorted(my_coordinates.keys() & author_coordinates.keys()):
    compare(f"{key}:coordinate_maximum",
            Fraction(my_coordinates[key]["max_coordinate_difference"]),
            Fraction(author_coordinates[key]["maximum_exact"]))
    compare(f"{key}:tested_vertices", my_coordinates[key]["vertex_count"],
            author_coordinates[key]["tested_vertices"])
    compare(f"{key}:B49_coordinate_pass", author_coordinates[key]["passed"], True)

compare("C_status", mine["status"], "complete_independent_single_mesh_review")
compare("B49_status", author["status"], "neutral_surface_preflight_pass")
compare("C_first_failure", mine["first_failure"], None)
compare("B49_first_failure", author["first_failure"], None)
compare("C_unperformed", mine["unperformed"], [])
compare("B49_unperformed", author["unperformed"], [])
compare("supervisor_completed", supervisor["completed"], True)
for phase in ("before", "after"):
    compare(f"{phase}_binding_count", len(integrity[phase]), 14)
    compare(f"{phase}_binding_all_same", all(r["same"] for r in integrity[phase]), True)

ledger = {
    "status": "independent_result_match" if not mismatches else "mismatch",
    "mismatches": mismatches,
    "scope": {"meshes": len(mine["mesh_checks"]), "coordinate_references": len(mine["coordinate_checks"]),
              "possible_pairs": mine["total_possible_pairs"], "aabb_separated": mine["total_aabb_separated"],
              "narrow_pairs": mine["total_narrow_pairs"], "input_triangles": mine["global_cells_used"]},
    "narrow_classes": {key: sum(r[key] for r in mine["mesh_checks"])
                       for key in ("disjoint", "legal_shared_edge", "legal_shared_vertex")},
    "binding_counts": {phase: len(integrity[phase]) for phase in ("before", "after")},
    "source_sha256": {"C_result": digest(mine_path), "B49_result": digest(author_path),
                      "supervisor": digest(supervisor_path), "integrity": digest(integrity_path)},
}
out = RUN / "data/independent_comparison.json"
out.write_text(json.dumps(ledger, ensure_ascii=False, indent=2, default=str) + "\n")
print(json.dumps({"status": ledger["status"], "mismatch_count": len(mismatches),
                  "scope": ledger["scope"], "narrow_classes": ledger["narrow_classes"]}, sort_keys=True))
if mismatches:
    raise RuntimeError("C versus B49 result mismatch; inspect ledger")
