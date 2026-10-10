"""C independent exact source/foot/stack audit from frozen actual geometry."""
import collections
import json
from fractions import Fraction
from pathlib import Path

from rational_geom import (
    area, bounds, boxes_touch, cut, height, intersection, orient, plane, pt,
    rat, segment_interval, subtract, union_covers_unit,
)

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data/source_audit.json"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/data/exact_source_coverage.json"
actual = json.loads(B38.read_text())
author = json.loads(B43.read_text())


def mesh_facets(obj, down):
    verts = [pt(v) for v in obj["vertices"]]
    rows = []
    for i, ids in enumerate(obj["triangles"]):
        xyz = [verts[j] for j in ids]
        poly = [v[:2] for v in xyz]
        a = area(poly)
        if (a < 0) if down else (a > 0):
            rows.append({"index": i, "ids": ids, "poly": orient(poly), "plane": plane(xyz)})
    return verts, rows


source = []
for name, mesh in actual["source_deck"].items():
    vertices = [pt(v) for v in mesh["vertices"]]
    for i, ids in enumerate(mesh["triangles"]):
        triangle = [vertices[j] for j in ids]
        poly = orient([v[:2] for v in triangle])
        source.append({"id": [name, i], "triangle": triangle, "poly": poly, "box": bounds(poly), "plane": plane(triangle)})

zero = sum(s["plane"] is None for s in source)
results = []
failures = []
original = {r["object"]: r for r in author["results"]}


for name, seat in (("B14.laser.fitted_plinth", True), ("B14.laser.foundation", False)):
    obj = actual["candidate"][name]
    verts, lowers = mesh_facets(obj, True)
    edge_counts = collections.Counter(tuple(sorted((a, b))) for f in lowers for a, b in zip(f["ids"], f["ids"][1:] + f["ids"][:1]))
    missing = []
    negative = []
    nominal_lower_fail = []
    source_pair_count = 0
    min_gap = None
    domains = {}
    positive_total = sum((area(f["poly"]) for f in lowers), Fraction(0))

    for f in lowers:
        idx = f["index"]
        xy = f["poly"]
        bottom_plane = f["plane"]
        assert bottom_plane is not None and area(xy) > 0
        bb = bounds(xy)
        residual = [xy]
        valid_domains = []
        for s in source:
            if not boxes_touch(bb, s["box"]):
                continue
            if s["plane"] is None:
                tri = s["triangle"]
                for a, b in zip(tri, tri[1:] + tri[:1]):
                    interval = segment_interval(a[:2], b[:2], xy)
                    if interval is None:
                        continue
                    for t in interval:
                        where = tuple(a[k] + t * (b[k] - a[k]) for k in range(2))
                        z = a[2] + t * (b[2] - a[2])
                        gap = height(bottom_plane, where) - z
                        min_gap = gap if min_gap is None else min(min_gap, gap)
                        if gap < 0:
                            negative.append([idx, s["id"], str(gap), "zero_projected"])
                        if seat and gap < Fraction(79, 10000):
                            nominal_lower_fail.append([idx, s["id"], str(gap), "zero_projected"])
                continue
            common = intersection(xy, s["poly"])
            if area(common) == 0:
                continue
            source_pair_count += 1
            diff = tuple(x - y for x, y in zip(bottom_plane, s["plane"]))
            gaps = [height(diff, p) for p in common]
            min_gap = min(gaps) if min_gap is None else min(min_gap, min(gaps))
            if min(gaps) < 0:
                negative.append([idx, s["id"], str(min(gaps)), "positive_projected"])
            if seat and min(gaps) < Fraction(79, 10000):
                nominal_lower_fail.append([idx, s["id"], str(min(gaps)), "positive_projected"])
            domain = s["poly"]
            if seat:
                domain = cut(domain, lambda p, d=diff: Fraction(81, 10000) - height(d, p))
            if area(domain) == 0:
                continue
            domain = orient(domain)
            valid_domains.append(domain)
            residual = [piece for old in residual for piece in subtract(old, domain)]
        if residual:
            missing.append({"triangle": idx, "area_exact": str(sum((area(p) for p in residual), Fraction(0))), "piece_count": len(residual)})
        domains[idx] = valid_domains

    boundary = []
    for (a, b), count in edge_counts.items():
        if count != 1:
            continue
        incident = [f for f in lowers if a in f["ids"] and b in f["ids"]]
        assert len(incident) == 1
        intervals = []
        for poly in domains[incident[0]["index"]]:
            interval = segment_interval(verts[a][:2], verts[b][:2], poly)
            if interval is not None:
                intervals.append(interval)
        if not union_covers_unit(intervals):
            boundary.append([a, b, incident[0]["index"]])

    thickness = None
    stack = None
    if seat:
        _, tops = mesh_facets(obj, False)
        maximum = Fraction(0)
        minimum = None
        top_missing = []
        for lower in lowers:
            rem = [lower["poly"]]
            for top in tops:
                if not boxes_touch(bounds(lower["poly"]), bounds(top["poly"])):
                    continue
                common = intersection(lower["poly"], top["poly"])
                if area(common) == 0:
                    continue
                vals = [height(top["plane"], p) - height(lower["plane"], p) for p in common]
                maximum = max(maximum, max(vals))
                minimum = min(vals) if minimum is None else min(minimum, min(vals))
                rem = [piece for old in rem for piece in subtract(old, top["poly"])]
            if rem:
                top_missing.append(lower["index"])
        thickness = {"max_exact": str(maximum), "min_exact": str(minimum), "top_missing": top_missing,
                     "below_22_142": maximum <= Fraction("22.142"),
                     "within_original_1e_4_representation": abs(float(maximum) - 21.12379276045118) <= 1e-4}

        foundation = actual["candidate"]["B14.laser.foundation"]
        fverts, fbottom = mesh_facets(foundation, True)
        highest_foundation_z = max(v[2] for v in fverts)
        contacts = []
        for top in tops:
            for base in fbottom:
                if top["plane"] != base["plane"] or not boxes_touch(bounds(top["poly"]), bounds(base["poly"])):
                    continue
                common = intersection(top["poly"], base["poly"])
                if area(common) > 0:
                    contacts.append(common)
        direct_area = sum((area(p) for p in contacts), Fraction(0))
        solid = Fraction(0)
        for lower in lowers:
            for common in contacts:
                if not boxes_touch(bounds(lower["poly"]), bounds(common)):
                    continue
                cut_poly = intersection(lower["poly"], common)
                if area(cut_poly) > 0:
                    solid = max(solid, *(highest_foundation_z - height(lower["plane"], p) for p in cut_poly))
        stack = {"direct_area_exact": str(direct_area), "solid_max_exact": str(max(maximum, solid)),
                 "within_original_1e_4_representation": abs(float(solid) - 23.62379276045118) <= 1e-4,
                 "air_counted": False}

    b = original[name]
    parity = {
        "bottom_count": len(lowers) == b["actual_lower_triangles"],
        "boundary_count": sum(c == 1 for c in edge_counts.values()) == b["actual_boundary_edges"],
        "footprint_area": str(positive_total) == b["footprint_projected_area_exact"],
        "minimum_gap": str(min_gap) == b["minimum_all_source_gap_exact"],
        "missing_count": len(missing) == len(b["uncovered_positive_area"]),
        "penetration_count": len(negative) == len(b["penetrations"]),
        "boundary_failure_count": len(boundary) == len(b["boundary_failures"]),
    }
    if seat:
        parity.update({"thickness_max": thickness["max_exact"] == b["thickness"]["maximum_exact"],
                       "thickness_min": thickness["min_exact"] == b["thickness"]["minimum_exact"],
                       "thickness_upper_coverage": thickness["top_missing"] == b["thickness"]["upper_coverage_missing"],
                       "stack_max": stack["solid_max_exact"] == b["fixed_stack"]["continuous_solid_stack_max_exact"],
                       "direct_area": stack["direct_area_exact"] == b["fixed_stack"]["actual_direct_contact_area_exact"]})
    row = {"object": name, "bottom_triangles": len(lowers), "boundary_edges": sum(c == 1 for c in edge_counts.values()),
           "source_positive_pairs": source_pair_count, "projected_area_exact": str(positive_total),
           "minimum_source_gap_exact": str(min_gap), "uncovered": missing, "penetrations": negative,
           "seat_nominal_lower_failures": nominal_lower_fail,
           "seat_nominal_upper_coverage_pass": (not missing) if seat else None,
           "seat_highest_source_gap_below_physical_0_02_proved": (not missing and not negative) if seat else None,
           "boundary_uncovered": boundary, "thickness": thickness, "fixed_stack": stack, "author_parity": parity}
    results.append(row)
    if missing or negative or nominal_lower_fail or boundary or not all(parity.values()):
        failures.append(name)

out = {"source_triangles": len(source), "zero_projected_source_triangles": zero,
       "results": results, "failures": failures,
       "scope": "Exact rational frozen source/seat/foundation projected domain; zero-projection line checks; physical gap and nominal representation separately; no finite joint or continuous-motion claim"}
OUT.write_text(json.dumps(out, indent=2))
print(json.dumps({"source_triangles": len(source), "zero_projected": zero,
                  "results": [{k: v for k, v in row.items() if k not in ("uncovered", "penetrations", "seat_nominal_lower_failures", "boundary_uncovered")} for row in results],
                  "failures": failures}, indent=2))
assert len(source) == 1931 and zero == 218 and not failures
