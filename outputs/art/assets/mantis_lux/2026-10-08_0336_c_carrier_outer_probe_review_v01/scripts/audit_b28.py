#!/usr/bin/env python3
"""Read-only independent arithmetic review of the B28 frozen base05 diagnosis."""

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def root_from_here():
    for p in Path(__file__).resolve().parents:
        if (p / "AGENTS.md").is_file():
            return p
    raise RuntimeError("AGENTS.md not found")


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(v):
    d = math.sqrt(dot(v, v))
    return [x / d for x in v]


def tri_normal(t):
    a, b, c = t["xyz"]
    return norm(cross(sub(b, a), sub(c, a)))


def plane_height(t, xy):
    a, b, c = t["xyz"]
    u, v = sub(b, a), sub(c, a)
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 1e-10:
        return None
    x, y = xy
    dx, dy = x - a[0], y - a[1]
    q = (dx * v[1] - dy * v[0]) / den
    r = (u[0] * dy - u[1] * dx) / den
    if min(q, r, 1 - q - r) < -1e-5:
        return None
    return a[2] + q * u[2] + r * v[2]


root = root_from_here()
run = Path(__file__).resolve().parents[1]
b28 = root / "outputs/art/assets/mantis_lux/2026-10-08_0305_carrier_checkpoint_base_probe_v28"
data = b28 / "data"
fixed = json.loads((data / "fixed_handoff.json").read_text())
actual = json.loads((data / "actual_base_geometry.json").read_text())
summary = json.loads((data / "base_summary.json").read_text())
analysis = json.loads((data / "diagnostic_analysis.json").read_text())
shoe = json.loads((data / "outer_shoe_scope.json").read_text())

hashes = []
for item in fixed["files"]:
    p = root / item["path"]
    hashes.append({"path": item["path"], "match": p.is_file() and
                   sha(p) == item["sha256"] and p.stat().st_size == item["bytes"]})
checkpoint = b28 / "models/checkpoints/carrier05_context_technical_checkpoint.blend"
checkpoint_match = sha(checkpoint) == sha(root / "outputs/art/assets/mantis_lux/2026-10-08_0207_single_carrier_trial_v25/workfiles/carrier05_t0.blend")

name = "B14.core.base.05"
band_stats = {}
normal_errors = {}
for version in ("R3", "a4", "t0"):
    d = actual[version][name]["evaluated"]
    tris = d["triangles"]
    normal_errors[version] = max(
        math.degrees(math.acos(max(-1, min(1, dot(tri_normal(t), t["normal"])))))
        for t in tris)
    by_id = {t["id"]: t for t in tris}
    edges = defaultdict(list)
    for t in tris:
        v = t["vertices"]
        for i in range(3):
            edges[tuple(sorted((v[i], v[(i + 1) % 3])))].append(t["id"])
    bands = {}
    for band in ("inner151_178", "outer178_193"):
        selected = {t["id"] for t in tris if t["role"] == "upper" and t["radial_band"] == band}
        angles = []
        for face_ids in edges.values():
            if len(face_ids) != 2 or not set(face_ids) <= selected:
                continue
            n0 = tri_normal(by_id[face_ids[0]])
            n1 = tri_normal(by_id[face_ids[1]])
            angle = math.degrees(math.acos(max(-1, min(1, dot(n0, n1)))))
            angles.append(angle)
        bands[band] = {"ids": sorted(selected), "internal_edges": len(angles),
                       "max_adjacent_angle_deg": max(angles),
                       "edges_above_20deg": sum(x > 20 for x in angles)}
    band_stats[version] = bands

inner = set(band_stats["t0"]["inner151_178"]["ids"])
outer = set(band_stats["t0"]["outer178_193"]["ids"])
accepted = set(summary["accepted_carrier_support"]["source_triangle_ids"])

# Reconstruct the proposed ruled strip using actual boundary edges, independently of B's derived per-point heights.
base_tris = actual["t0"][name]["evaluated"]["triangles"]
base_verts = actual["t0"][name]["evaluated"]["vertices"]
edge_counts = Counter()
for t in base_tris:
    if t["id"] not in outer:
        continue
    v = t["vertices"]
    for i in range(3):
        edge_counts[tuple(sorted((v[i], v[(i + 1) % 3])))] += 1
boundary = [(base_verts[i], base_verts[j]) for (i, j), n in edge_counts.items() if n == 1]
outer_triangles = [t for t in base_tris if t["id"] in outer]


def ruled_height(point):
    x, y, _ = point
    x2, y2 = x, y + 67.5
    radius = math.hypot(x2, y2)
    dx, dy = x2 / radius, y2 / radius
    hits = []
    for a, b in boundary:
        ax, ay = a[0], a[1] + 67.5
        vx, vy = b[0] - a[0], b[1] - a[1]
        # rho*d = a + lambda*v
        den = dx * (-vy) - dy * (-vx)
        if abs(den) < 1e-10:
            continue
        rho = (ax * (-vy) - ay * (-vx)) / den
        lam = (dx * ay - dy * ax) / den
        if -1e-5 <= lam <= 1 + 1e-5 and rho > 0:
            hits.append((rho, a[2] + lam * (b[2] - a[2])))
    hits.sort()
    if len(hits) < 2 or hits[-1][0] - hits[0][0] < 1:
        return None
    near, far = hits[0], hits[-1]
    return near[1] + (far[1] - near[1]) * (radius - near[0]) / (far[0] - near[0])


foot_rows = analysis["outer_foot"]["samples"]
foot_results = []
for row in foot_rows:
    point = row["point"]
    actual_heights = [z for t in outer_triangles if (z := plane_height(t, point[:2])) is not None]
    old_height = max(actual_heights) if actual_heights else None
    proposed_height = ruled_height(point)
    foot_results.append({
        "old_height": old_height,
        "ruled_height": proposed_height,
        "predicted_gap": point[2] - proposed_height if proposed_height is not None else None,
        "old_height_delta_to_author": None if old_height is None else old_height - row["actual_base_height"],
        "ruled_delta_to_author": None if proposed_height is None else proposed_height - row["ruled_height"],
    })
valid = [x for x in foot_results if x["predicted_gap"] is not None]

# Actual downward face scope: recalculate the lower perimeter from world vertices.
lower = shoe["actual_a4_downward_triangles"]
shoe_edges = Counter()
for t in lower:
    v = [tuple(p) for p in t["xyz"]]
    for i in range(3):
        shoe_edges[tuple(sorted((v[i], v[(i + 1) % 3])))] += 1
shoe_perimeter = [edge for edge, n in shoe_edges.items() if n == 1]
shoe_nonmanifold = sum(n > 2 for n in shoe_edges.values())

result = {
    "fixed_sha256": sha(data / "fixed_handoff.json"),
    "hashes_checked": len(hashes), "hashes_matching": sum(x["match"] for x in hashes),
    "hash_failures": [x for x in hashes if not x["match"]],
    "checkpoint_matches_B25_t0": checkpoint_match,
    "a4_t0_base05_record_equal": actual["a4"][name] == actual["t0"][name],
    "used_material_slot0_equal_R3_a4_t0":
        actual["R3"][name]["evaluated"]["materials"][0] ==
        actual["a4"][name]["evaluated"]["materials"][0] ==
        actual["t0"][name]["evaluated"]["materials"][0],
    "normal_reconstruction_max_error_deg": normal_errors,
    "bands": band_stats,
    "protect_inner_97_exact": inner == set(analysis["protected_upper_inner_ids"]) and len(inner) == 97,
    "proposed_outer_72_exact": outer == set(analysis["proposed_outer_ids"]) and len(outer) == 72,
    "accepted_source_61_subset_inner": len(accepted) == 61 and accepted <= inner and not accepted & outer,
    "outer_boundary_edges": len(boundary),
    "shoe": {
        "lower_triangle_count": len(lower),
        "lower_ids_complete": sorted(t["id"] for t in lower) == list(range(164)),
        "lower_perimeter_edges": len(shoe_perimeter),
        "nonmanifold_lower_edges": shoe_nonmanifold,
        "brace_sample_count": len(shoe["existing_brace_contact_samples"]),
        "missing_before_model_contract": shoe["missing_before_model_contract"],
    },
    "foot_preflight": {
        "samples": len(foot_results),
        "valid_ruled": len(valid),
        "new_gap_range": [min(x["predicted_gap"] for x in valid), max(x["predicted_gap"] for x in valid)],
        "new_gap_over_0_02_count": sum(abs(x["predicted_gap"]) > 0.02 for x in valid),
        "max_abs_old_height_delta_to_author": max(abs(x["old_height_delta_to_author"]) for x in foot_results),
        "max_abs_ruled_delta_to_author": max(abs(x["ruled_delta_to_author"]) for x in foot_results),
    },
    "scope": "Frozen extracted data and numeric method only; no C Blender reopen or actual repaired mesh",
}
(run / "data/audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in result.items() if k not in ("bands", "shoe")}, ensure_ascii=False))
ok = (
    result["hashes_checked"] == result["hashes_matching"]
    and result["checkpoint_matches_B25_t0"] and result["a4_t0_base05_record_equal"]
    and result["used_material_slot0_equal_R3_a4_t0"]
    and result["protect_inner_97_exact"] and result["proposed_outer_72_exact"]
    and result["accepted_source_61_subset_inner"]
    and result["shoe"]["lower_triangle_count"] == 164
    and result["shoe"]["lower_ids_complete"]
    and result["shoe"]["lower_perimeter_edges"] == 34
    and result["shoe"]["nonmanifold_lower_edges"] == 0
    and result["foot_preflight"]["samples"] == 1148
    and result["foot_preflight"]["valid_ruled"] == 1148
    and result["foot_preflight"]["new_gap_over_0_02_count"] == 117
    and result["foot_preflight"]["max_abs_old_height_delta_to_author"] < 1e-5
    and result["foot_preflight"]["max_abs_ruled_delta_to_author"] < 1e-5
)
raise SystemExit(0 if ok else 1)
