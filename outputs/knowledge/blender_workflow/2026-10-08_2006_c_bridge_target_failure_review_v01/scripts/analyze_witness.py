"""Independent exact-rational audit of the frozen B41 four-point first-failure domain."""
from pathlib import Path
from fractions import Fraction as F
import hashlib
import json
import math

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B41 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1921_shield_finite_execution_v41"
B27 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data"

def read(p):
    return json.loads(p.read_text())

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def exact_point(p):
    return tuple(F(v) for v in p[:2])

def rat_point(p):
    return tuple(F(int(x[0]), int(x[1])) for x in p)

def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])

def edges(poly):
    return zip(poly, poly[1:] + poly[:1])

def area(poly):
    return sum(cross(a, b) for a, b in edges(poly)) / 2

def bbox(poly):
    return tuple((min(p[i] for p in poly), max(p[i] for p in poly)) for i in range(2))

def box_overlap(a, b):
    return all(not (a[i][1] < b[i][0] or b[i][1] < a[i][0]) for i in range(2))

def on_edge(p, a, b):
    return cross(sub(p, a), sub(b, a)) == 0 and all(min(a[i], b[i]) <= p[i] <= max(a[i], b[i]) for i in range(2))

def locate(p, poly):
    inside = False
    for a, b in edges(poly):
        if on_edge(p, a, b):
            return 0
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > p[0]:
                inside = not inside
    return 1 if inside else -1

def clip(subject, clipper):
    """Exact closed half-plane intersection with a convex clip polygon."""
    out = list(subject)
    sense = 1 if area(clipper) > 0 else -1
    for a, b in edges(clipper):
        old, out = out, []
        if not old:
            break
        for u, v in edges(old):
            du = sense * cross(sub(b, a), sub(u, a))
            dv = sense * cross(sub(b, a), sub(v, a))
            if du >= 0:
                out.append(u)
            if (du >= 0) != (dv >= 0):
                t = du / (du - dv)
                out.append((u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])))
        out = [p for i, p in enumerate(out) if i == 0 or p != out[i - 1]]
        if len(out) > 1 and out[0] == out[-1]:
            out.pop()
    return out

def fmt(q):
    return [str(q.numerator), str(q.denominator)]

def dist_to_segment(p, a, b):
    x, y = map(float, p)
    ax, ay = map(float, a)
    bx, by = map(float, b)
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))) if dx * dx + dy * dy else 0.0
    return math.hypot(x - ax - t * dx, y - ay - t * dy)

packet_path = B41 / "data/final_handoff.json"
assert digest(packet_path) == "882fcc94776735bdaaefe7cf855cf125a92cb1e23af47c612a2d51033defbd88"
packet = read(packet_path)
assert len(packet["files"]) == 52 and len(packet["inputs"]) == 204
bad = []
unique = {}
for item in packet["files"] + packet["inputs"]:
    p = ROOT / item["path"]
    if item["path"] not in unique:
        unique[item["path"]] = digest(p) if p.is_file() else None
    if unique[item["path"]] != item["sha256"]:
        bad.append(item["path"])
assert not bad, bad

failure = read(B41 / "data/first_failure.json")
assert failure["code"] == "bridge_target_uncovered" and failure["witness"]["cell"] == "B26.inner.1.atlas.000210"
witness = [rat_point(p) for p in failure["witness"]["domain"]]
assert len(witness) == 4 and area(witness) > 0
center = tuple(sum(p[i] for p in witness) / len(witness) for i in range(2))
bridge = read(B27 / "bridge_proposal_v3.json")
proposal = read(B27 / "updated_proposal_final_v3.json")
inner = next(p for plate in proposal["plates"].values() for p in plate["parts"] if p["id"] == "B26.inner.1")
physical = [exact_point(p) for p in inner["geometry"]["boundary"]]
local = [exact_point(p) for p in bridge["local_boundary"]]
if local[0] == local[-1]:
    local.pop()
assert len(bridge["surfaces"]) == 1840
assert not inner["geometry"].get("holes")
assert len(local) == 4 and all(cross(sub(local[(i + 1) % 4], local[i]), sub(local[(i + 2) % 4], local[(i + 1) % 4])) * area(local) > 0 for i in range(4))
in_local = clip(witness, local)
local_intersection_area = abs(area(in_local)) if len(in_local) >= 3 else F(0)
locs = {"local_vertices": [locate(p, local) for p in witness],
        "physical_vertices": [locate(p, physical) for p in witness],
        "local_center": locate(center, local), "physical_center": locate(center, physical)}
def proper_cross(a, b, c, d):
    ab_c, ab_d = cross(sub(b, a), sub(c, a)), cross(sub(b, a), sub(d, a))
    cd_a, cd_b = cross(sub(d, c), sub(a, c)), cross(sub(d, c), sub(b, c))
    return ab_c * ab_d < 0 and cd_a * cd_b < 0

physical_edge_crossings = [(i, j) for i, (a, b) in enumerate(edges(witness))
                           for j, (c, d) in enumerate(edges(physical)) if proper_cross(a, b, c, d)]
assert all(v >= 0 for v in locs["physical_vertices"]) and not physical_edge_crossings

wbox = bbox(witness)
target_hits = []
for surface in bridge["surfaces"]:
    tri = [exact_point(p) for p in surface["bottom_vertices"]]
    if not box_overlap(wbox, bbox(tri)):
        continue
    overlap = clip(witness, tri)
    a = abs(area(overlap)) if len(overlap) >= 3 else F(0)
    target_hits.append({"id": surface["id"], "positive_area": a > 0, "overlap_area": fmt(a),
                        "overlap_area_float": float(a),
                        "tri_vertices": [[float(x) for x in p] for p in tri]})
covered_sum = sum((F(int(h["overlap_area"][0]), int(h["overlap_area"][1])) for h in target_hits), F(0))
assert covered_sum <= abs(area(witness))

side_segments = []
for side, curve in bridge["boundary_curves"].items():
    for i, segment in enumerate(curve["segments"]):
        a, b = exact_point(segment["world_a"]), exact_point(segment["world_b"])
        side_segments.append({"side": side, "index": i,
                              "center_distance_m": dist_to_segment(center, a, b),
                              "witness_vertex_distances_m": [dist_to_segment(p, a, b) for p in witness],
                              "endpoints": [[float(v) for v in a], [float(v) for v in b]]})
assert len(side_segments) == 18
side_segments.sort(key=lambda s: s["center_distance_m"])

out = {"packet": {"files": 52, "inputs": 204, "unique_paths": len(unique), "hash_differences": bad},
       "cell": failure["witness"]["cell"], "witness_vertices_xy_m": [[float(x) for x in p] for p in witness],
       "witness_area_exact": fmt(area(witness)), "witness_area_m2": float(area(witness)),
       "witness_bbox_xy_m": [[float(a), float(b)] for a, b in wbox],
       "witness_center_xy_m": [float(x) for x in center],
       "location": locs, "physical_edge_crossings": physical_edge_crossings,
       "local_intersection_area_exact": fmt(local_intersection_area),
       "local_intersection_area_m2": float(local_intersection_area),
       "local_area_m2": float(area(local)), "physical_area_m2": float(area(physical)),
       "target_triangle_count": len(bridge["surfaces"]), "bbox_candidate_count": len(target_hits),
       "target_hits": target_hits, "covered_area_sum_exact": fmt(covered_sum),
       "covered_area_sum_m2": float(covered_sum),
       "uncovered_area_exact": fmt(area(witness) - covered_sum),
       "uncovered_area_m2": float(area(witness) - covered_sum),
       "side_segments_count": len(side_segments), "nearest_side_segments": side_segments[:6],
       "method": "Fraction(binary64 frozen coordinates) and independent exact shoelace/convex half-plane clipping; all 1840 target triangles bbox tested"}
(RUN / "data/independent_witness_geometry_v2.json").write_text(json.dumps(out, indent=2))
print(json.dumps({k: out[k] for k in ["packet", "cell", "witness_area_m2", "location", "local_intersection_area_m2", "bbox_candidate_count", "target_hits", "covered_area_sum_m2", "uncovered_area_m2", "side_segments_count", "nearest_side_segments"]}, indent=2))
