"""C independent rational audit of B37's saved first failed atomic cell.

Reads frozen input and graph data; does not invoke B37 algorithms or mutate them.
"""
import json
import math
from fractions import Fraction as F
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1755_shield_full_domain_numeric_v37/data"
PROPOSAL = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json"
SOURCE = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json"


def ratpoint(p):
    return (F(p[0]), F(p[1]))


def floatpoint(p):
    return (F.from_float(float(p[0])), F.from_float(float(p[1])))


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def orient(a, b, p):
    return cross(sub(b, a), sub(p, a))


def twice_area(poly):
    return sum(cross(a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


def ring(poly, convert=floatpoint):
    pts = [convert(p) for p in poly]
    return pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts


def location(p, poly):
    # Independent winding-number implementation, with exact boundary detection.
    winding = 0
    for a, b in zip(poly, poly[1:] + poly[:1]):
        side = orient(a, b, p)
        if side == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]):
            return "boundary"
        if a[1] <= p[1] < b[1] and side > 0:
            winding += 1
        elif b[1] <= p[1] < a[1] and side < 0:
            winding -= 1
    return "inside" if winding else "outside"


def clip_convex(subject, clipper):
    # Exact Sutherland-Hodgman intersection. All frozen root source pieces are convex.
    sign = 1 if twice_area(clipper) > 0 else -1
    out = subject[:]
    for a, b in zip(clipper, clipper[1:] + clipper[:1]):
        old, out = out, []
        if not old:
            break
        for p, q in zip(old, old[1:] + old[:1]):
            dp = sign * orient(a, b, p)
            dq = sign * orient(a, b, q)
            pin, qin = dp >= 0, dq >= 0
            if pin:
                out.append(p)
            if pin != qin:
                t = dp / (dp - dq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def convex(poly):
    turns = [orient(a, b, c) for a, b, c in zip(poly, poly[1:] + poly[:1], poly[2:] + poly[:2])]
    return all(t >= 0 for t in turns) or all(t <= 0 for t in turns)


def original_intersection(first, second):
    a, b = [ratpoint(p) for p in g["original_segments"][first]["endpoints"]]
    c, d = [ratpoint(p) for p in g["original_segments"][second]["endpoints"]]
    u, v = sub(b, a), sub(d, c)
    denom = cross(u, v)
    if denom == 0:
        return None
    t = cross(sub(c, a), v) / denom
    s = cross(sub(c, a), u) / denom
    return (a[0] + t * u[0], a[1] + t * u[1]) if 0 <= t <= 1 and 0 <= s <= 1 else None


def triangulate(poly):
    """Exact ear triangulation for the few nonconvex frozen source polygons."""
    sign = 1 if twice_area(poly) > 0 else -1
    rest = poly[:]
    triangles = []
    while len(rest) > 3:
        found = False
        for i in range(len(rest)):
            a, b, c = rest[i - 1], rest[i], rest[(i + 1) % len(rest)]
            if sign * orient(a, b, c) <= 0:
                continue
            tri = [a, b, c]
            if any(location(p, tri) != "outside" for j, p in enumerate(rest) if j not in ((i - 1) % len(rest), i, (i + 1) % len(rest))):
                continue
            triangles.append(tri)
            del rest[i]
            found = True
            break
        if not found:
            raise ValueError("frozen source polygon cannot be exactly ear-triangulated")
    triangles.append(rest)
    if sum(abs(twice_area(t)) for t in triangles) != abs(twice_area(poly)):
        raise ValueError("source polygon triangulation changed exact area")
    return triangles


g = json.loads((B / "graph_B26.root.1.json").read_text())
failure = json.loads((B / "first_failure.json").read_text())
proposal = json.loads(PROPOSAL.read_text())
root = next(p for plate in proposal["plates"].values() for p in plate["parts"] if p["id"] == "B26.root.1")
cell = next(c for c in g["cells"] if c["id"] == failure["detail"]["cell"])
ids = cell["rings"][0]
pts = [ratpoint(g["nodes"][i]["exact_xy"]) for i in ids]
reported = [ratpoint(p) for p in failure["detail"]["rings"][0]]
witness = ratpoint(failure["detail"]["witness"])
centroid = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
area = abs(twice_area(pts)) / 2
outline = ring(root["geometry"]["boundary"])
root_triangles = triangulate(outline)
root_overlap = F(0)
for tri in root_triangles:
    inside_piece = clip_convex(pts, tri)
    if len(inside_piece) >= 3:
        root_overlap += abs(twice_area(inside_piece)) / 2
source_pieces = []
for piece in root["source_pieces"]:
    poly = ring(piece["polygon"]["boundary"])
    source_pieces.append({"id": piece["domain_index"], "source": piece["source"], "poly": poly, "triangles": triangulate(poly)})

piece_witness_owners = [s["id"] for s in source_pieces if location(witness, s["poly"]) != "outside"]
piece_centroid_owners = [s["id"] for s in source_pieces if location(centroid, s["poly"]) != "outside"]
piece_hits = []
for s in source_pieces:
    piece_area = F(0)
    for tri in s["triangles"]:
        inter = clip_convex(pts, tri)
        if len(inter) >= 3:
            piece_area += abs(twice_area(inter)) / 2
    if piece_area > 0:
        piece_hits.append({"id": s["id"], "source": s["source"], "intersection_area": str(piece_area)})

# Distinguish a hole in the approved source-piece domain from a hole in the
# original raw triangles. Test all frozen source triangles with an exact bbox
# and polygon intersection; vertical projections have zero area by definition.
raw = json.loads(SOURCE.read_text())
raw_order = [(obj, i, tri, data) for obj, data in raw.items() for i, tri in enumerate(data["triangles"])]
raw_hits = []
raw_witness = []
raw_candidate_count = 0
for obj, data in raw.items():
    for i, tri in enumerate(data["triangles"]):
        poly = [floatpoint(data["vertices"][j]) for j in tri["vertex_indices"]]
        if location(witness, poly) != "outside":
            raw_witness.append({"object": obj, "triangle": i, "polygon": tri["polygon_index"], "projection_area": str(abs(twice_area(poly)) / 2)})
        if max(p[0] for p in poly) < min(p[0] for p in pts) or min(p[0] for p in poly) > max(p[0] for p in pts) or max(p[1] for p in poly) < min(p[1] for p in pts) or min(p[1] for p in poly) > max(p[1] for p in pts):
            continue
        raw_candidate_count += 1
        if twice_area(poly) == 0:
            continue
        inter = clip_convex(pts, poly)
        if len(inter) >= 3 and abs(twice_area(inter)) > 0:
            raw_hits.append({"object": obj, "triangle": i, "polygon": tri["polygon_index"], "intersection_area": str(abs(twice_area(inter)) / 2), "intersection_area_m2": float(abs(twice_area(inter)) / 2)})

# Link each failed-cell graph edge to an actual frozen original constraint
# segment and verify rational collinearity/subsegment membership.
edge_by_nodes = {frozenset(e["nodes"]): e for e in g["edges"]}
constraint_by_id = {c["id"]: c for c in g["constraints"]}
edge_trace = []
for a, b in zip(ids, ids[1:] + ids[:1]):
    edge = edge_by_nodes[frozenset((a, b))]
    provenance = []
    for origin in edge["origins"]:
        original = g["original_segments"][origin["original_segment"]]
        u, v = map(ratpoint, original["endpoints"])
        ea, eb = (ratpoint(g["nodes"][n]["exact_xy"]) for n in (a, b))
        subsegment = all(orient(u, v, p) == 0 and min(u[0], v[0]) <= p[0] <= max(u[0], v[0]) and min(u[1], v[1]) <= p[1] <= max(u[1], v[1]) for p in (ea, eb))
        for c in original["origins"]:
            constraint = constraint_by_id[c["constraint"]]
            cring = [ratpoint(p) for p in constraint["rings"][c["ring"]]]
            ca, cb = cring[c["edge"]], cring[(c["edge"] + 1) % len(cring)]
            cid = c["constraint"]
            if cid.endswith(".outline"):
                frozen = outline
            elif ".source." in cid:
                frozen = source_pieces[int(cid.rsplit(".", 1)[1])]["poly"]
            elif ".raw." in cid:
                obj, ti, tri, data = raw_order[int(cid.rsplit(".", 1)[1])]
                frozen = [floatpoint(data["vertices"][j]) for j in tri["vertex_indices"]]
            else:
                frozen = []
            input_binding = bool(frozen) and cring == frozen
            provenance.append({"constraint": cid, "constraint_metadata": constraint.get("metadata"), "original_segment": origin["original_segment"], "edge_is_subsegment": subsegment, "original_matches_saved_constraint_edge": {u, v} == {ca, cb}, "saved_constraint_matches_frozen_input": input_binding})
    edge_trace.append({"edge_id": edge["id"], "nodes": [a, b], "origins": provenance})

all_edge_origins = 0
bad_saved_edge_provenance = []
for e in g["edges"]:
    if not e["origins"]:
        bad_saved_edge_provenance.append(e["id"])
    all_edge_origins += len(e["origins"])

recomputed_nodes = {
    "129_outline_source": original_intersection(0, 20),
    "130_outline_raw": original_intersection(0, 159),
    "131_source_raw": original_intersection(20, 159),
}
longest_edge = max(math.hypot(float(a[0] - b[0]), float(a[1] - b[1])) for a, b in zip(pts, pts[1:] + pts[:1]))

checks = {
    "saved_graph_failure_cell_identity": cell["id"] == "cell.000001" and pts == reported and cell["area"] == failure["detail"]["exact_area"],
    "independent_shoelace_positive_exact_area": area == F(failure["detail"]["exact_area"]) and area > 0,
    "witness_and_centroid_strictly_inside_root": location(witness, outline) == location(centroid, outline) == "inside" and location(witness, pts) == location(centroid, pts) == "inside",
    "entire_positive_cell_inside_approved_root": root_overlap == area,
    "all_51_source_piece_polygons_exactly_triangulated": len(source_pieces) == 51 and all(len(s["triangles"]) == len(s["poly"]) - 2 for s in source_pieces),
    "no_declared_piece_owner_at_two_points": not piece_witness_owners and not piece_centroid_owners,
    "entire_positive_cell_has_zero_source_piece_intersection": not piece_hits,
    "three_failure_edges_have_frozen_provenance": len(edge_trace) == 3 and all(t["origins"] and all(o["edge_is_subsegment"] and o["original_matches_saved_constraint_edge"] and o["saved_constraint_matches_frozen_input"] for o in t["origins"]) for t in edge_trace),
    "all_saved_graph_edges_have_some_origin": len(g["edges"]) == 1766 and not bad_saved_edge_provenance,
    "all_three_vertices_recomputed_from_original_constraints": recomputed_nodes["129_outline_source"] == ratpoint(g["nodes"][129]["exact_xy"]) and recomputed_nodes["130_outline_raw"] == ratpoint(g["nodes"][130]["exact_xy"]) and recomputed_nodes["131_source_raw"] == ratpoint(g["nodes"][131]["exact_xy"]),
}
out = {
    "checks": checks,
    "passed": all(checks.values()),
    "exact_area": str(area),
    "area_m2": float(area),
    "witness": [str(v) for v in witness],
    "centroid": [str(v) for v in centroid],
    "root_membership": {"witness": location(witness, outline), "centroid": location(centroid, outline)},
    "root_cell_intersection_area": str(root_overlap),
    "source_piece_witness_owners": piece_witness_owners,
    "source_piece_centroid_owners": piece_centroid_owners,
    "positive_source_piece_intersections": piece_hits,
    "source_piece_convex_count": sum(convex(s["poly"]) for s in source_pieces),
    "raw_source": {"bbox_candidates": raw_candidate_count, "witness_owners": raw_witness, "positive_intersections": raw_hits},
    "failure_edge_provenance": edge_trace,
    "all_graph_edge_origin_entries": all_edge_origins,
    "bad_saved_edge_provenance": bad_saved_edge_provenance,
    "recomputed_nodes": {k: None if p is None else [str(v) for v in p] for k, p in recomputed_nodes.items()},
    "longest_edge_m": longest_edge,
    "altitude_relative_to_longest_edge_m": 2 * float(area) / longest_edge,
    "binary64_alias": g["nodes"][ids[0]]["binary64_xy"] == g["nodes"][ids[2]]["binary64_xy"],
    "float32_alias": g["nodes"][ids[0]]["float32_xy"] == g["nodes"][ids[2]]["float32_xy"],
    "scope": "Exact frozen input/graph audit; no B graph reconstruction, no float32 mapping stage, no model."
}
(RUN / "data/atomic_cell_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks, "area_m2": out["area_m2"], "raw_hits": len(raw_hits), "raw_witness": len(raw_witness), "edge_origins": all_edge_origins}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
