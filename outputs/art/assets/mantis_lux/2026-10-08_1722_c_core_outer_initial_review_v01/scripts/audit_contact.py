"""Independent C full-foot overlay and carrier sample audit of reopened meshes."""
import json
import math
from collections import Counter
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union

RUN = Path(__file__).resolve().parent.parent
data = json.loads((RUN / "data/actual_scene.json").read_text())
shoe = data["candidate_targets"]["B16.core.contact.outer.1"]["evaluated"]
base = data["candidate_targets"]["B14.core.base.05"]["evaluated"]
carrier = data["neighbors"]["B16.core.contact.carrier.05"]
backing = data["neighbors"]["B16.core.band_backing.05"]


def tri(g, t):
    return [g["vertices"][i] for i in t["vertices"]]


def signed_xy(x):
    return (x[1][0] - x[0][0]) * (x[2][1] - x[0][1]) - (x[1][1] - x[0][1]) * (x[2][0] - x[0][0])


def xy_poly(x):
    return Polygon([p[:2] for p in x])


def plane_z(x, p):
    a, b, c = x
    den = signed_xy(x)
    u = ((p[0] - a[0]) * (c[1] - a[1]) - (p[1] - a[1]) * (c[0] - a[0])) / den
    v = ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / den
    return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])


def bounds(poly):
    return poly.bounds


def may_overlap(a, b):
    return a[0] <= b[2] + 1e-7 and b[0] <= a[2] + 1e-7 and a[1] <= b[3] + 1e-7 and b[1] <= a[3] + 1e-7


def polygons(g, sign):
    out = []
    for i, t in enumerate(g["triangles"]):
        x = tri(g, t)
        if signed_xy(x) * sign <= 1e-8:
            continue
        poly = xy_poly(x)
        if poly.area > 1e-8:
            out.append((i, x, poly, bounds(poly)))
    return out


def areal_components(shape):
    if shape.is_empty:
        return []
    if shape.geom_type == "Polygon":
        return [shape]
    if hasattr(shape, "geoms"):
        return [x for g in shape.geoms for x in areal_components(g)]
    return []


shoe_lower = polygons(shoe, -1)
shoe_top = polygons(shoe, +1)
base_top = polygons(base, +1)
assert len(shoe_lower) == len(shoe_top) == 164
assert len(base_top) == 129

lower_union = unary_union([x[2] for x in shoe_lower])
top_union = unary_union([x[2] for x in shoe_top])
base_union = unary_union([x[2] for x in base_top])
lower_total = sum(x[2].area for x in shoe_lower)
gap_values = []
gap_areas = 0.0
touches = Counter()
negative_examples = []
for li, lx, lp, lb in shoe_lower:
    for bi, bx, bp, bb in base_top:
        if not may_overlap(lb, bb):
            continue
        inter = lp.intersection(bp)
        for comp in areal_components(inter):
            if comp.area < 1e-10:
                continue
            gap_areas += comp.area
            touches[li] += 1
            for xy in comp.exterior.coords:
                gap = plane_z(lx, xy) - plane_z(bx, xy)
                gap_values.append(gap)
                if gap < -0.0001 and len(negative_examples) < 5:
                    negative_examples.append([li, bi, list(xy), gap])

shoe_metrics = {
    "lower_triangles": len(shoe_lower), "top_triangles": len(shoe_top),
    "projected_lower_area_m2": lower_union.area,
    "projected_top_area_m2": top_union.area,
    "lower_triangle_sum_area_m2": lower_total,
    "lower_overlap_area_m2": max(0, lower_total - lower_union.area),
    "top_missing_from_lower_area_m2": top_union.difference(lower_union).area,
    "lower_missing_from_top_area_m2": lower_union.difference(top_union).area,
    "base_coverage_missing_m2": lower_union.difference(base_union).area,
    "overlap_piece_area_m2": gap_areas,
    "lower_triangles_with_base_overlap": len(touches),
    "minimum_analytic_gap_m": min(gap_values),
    "maximum_analytic_gap_m": max(gap_values),
    "negative_examples": negative_examples,
}


def source_hits(xy):
    hits = []
    for i, x, poly, box in base_top:
        if not may_overlap((xy[0], xy[1], xy[0], xy[1]), box):
            continue
        if poly.buffer(1e-5).covers(Polygon([(xy[0]-1e-8,xy[1]-1e-8),(xy[0]+1e-8,xy[1]-1e-8),(xy[0],xy[1]+1e-8)])):
            hits.append((plane_z(x, xy), i))
    return hits


def carrier_roles():
    roles = {"lower": set(), "top": set(), "wall": set(), "unknown": set()}
    for i, t in enumerate(carrier["triangles"]):
        x = tri(carrier, t)
        n = signed_xy(x)
        if n < -1e-8 and max(p[2] for p in x) < 238.9999:
            role = "lower"
        elif n > 1e-8 and all(abs(p[2] - 239.0) < 1e-4 for p in x):
            role = "top"
        elif abs(n) < 1e-8:
            role = "wall"
        else:
            role = "unknown"
        roles[role].add(i)
    return roles


roles = carrier_roles()
sample_reconstruction_tolerance = 5e-5
lower_stats = Counter()
top_stats = Counter()
lower_gap = []
top_gap = []
reconstruction_max = 0.0
for row in data["carrier_ray_samples"]["lower"]:
    lower_stats["samples"] += 1
    x = tri(carrier, carrier["triangles"][row["triangle"]])
    p = row["point"]
    expect = [sum(x[j][k] * row["weights"][j] for j in range(3)) / 6 for k in range(3)]
    rec = math.dist(p, expect)
    reconstruction_max = max(reconstruction_max, rec)
    if row["triangle"] not in roles["lower"] or rec > sample_reconstruction_tolerance:
        lower_stats["coordinate_failures"] += 1
    hits = source_hits(p[:2])
    if not hits:
        lower_stats["missing_source"] += 1
        continue
    z = max(h[0] for h in hits)
    accepted_ids = {i for h, i in hits if abs(h-z) < 0.0001}
    gap = p[2] - z
    lower_gap.append(gap)
    if abs(gap-0.005) > 0.0001 or abs(gap) > 0.02:
        lower_stats["gap_failures"] += 1
    for direction in ("down", "up"):
        ray = row[direction]
        if ray["triangle"] is None:
            lower_stats["missing_ray"] += 1
        else:
            if ray["triangle"] not in accepted_ids:
                lower_stats["ray_source_id_failures"] += 1
            if abs(ray["point"][2]-z) > 0.0001 or abs(p[2]-ray["point"][2]) > 0.02 or ray["normal"][2] <= 0:
                lower_stats["ray_gap_or_normal_failures"] += 1

for row in data["carrier_ray_samples"]["top"]:
    top_stats["samples"] += 1
    x = tri(carrier, carrier["triangles"][row["triangle"]])
    p = row["point"]
    expect = [sum(x[j][k] * row["weights"][j] for j in range(3)) / 6 for k in range(3)]
    rec = math.dist(p, expect)
    reconstruction_max = max(reconstruction_max, rec)
    if row["triangle"] not in roles["top"] or rec > sample_reconstruction_tolerance:
        top_stats["coordinate_failures"] += 1
    ray = row["up"]
    if ray["triangle"] is None:
        top_stats["missing_ray"] += 1
    else:
        gap = ray["point"][2] - p[2]
        top_gap.append(gap)
        if gap < -0.0001 or gap > 0.02:
            top_stats["gap_failures"] += 1
        if ray["normal"][2] >= 0:
            top_stats["normal_failures"] += 1

carrier_metrics = {"roles": {k:len(v) for k,v in roles.items()}, "lower": dict(lower_stats), "top": dict(top_stats),
                   "lower_gap_range_m": [min(lower_gap), max(lower_gap)] if lower_gap else None,
                   "top_gap_range_m": [min(top_gap), max(top_gap)] if top_gap else None,
                   "maximum_sample_reconstruction_error_m": reconstruction_max}

checks = {
    "shoe_projection_contiguous": shoe_metrics["lower_overlap_area_m2"] < 1e-5 and shoe_metrics["top_missing_from_lower_area_m2"] < 1e-5 and shoe_metrics["lower_missing_from_top_area_m2"] < 1e-5,
    "full_shoe_base_coverage": shoe_metrics["base_coverage_missing_m2"] < 1e-5 and len(touches) == len(shoe_lower) and abs(gap_areas-lower_union.area) < 1e-5,
    "full_shoe_five_mm_contact": min(gap_values) >= 0.0045 and max(gap_values) <= 0.0055,
    "carrier_3640_lower": lower_stats["samples"] == 3640 and all(v == 0 for k,v in lower_stats.items() if k != "samples") and min(lower_gap) >= 0.0045 and max(lower_gap) <= 0.0055,
    "carrier_3640_top": top_stats["samples"] == 3640 and all(v == 0 for k,v in top_stats.items() if k != "samples"),
    "carrier_roles_complete": len(roles["lower"]) == 130 and len(roles["top"]) == 130 and not roles["unknown"],
}
result = {"checks": checks, "passed": all(checks.values()), "shoe_base": shoe_metrics, "carrier": carrier_metrics,
          "source": "Independent C analytic overlay of actual evaluated meshes; ray-hit extraction from independently reopened Blender candidate"}
(RUN/"data/contact_audit.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"shoe":shoe_metrics,"carrier":carrier_metrics}))
raise SystemExit(0 if result["passed"] else 1)
