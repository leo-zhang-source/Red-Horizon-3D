"""Exact comparison of B27 end-edge coordinates with its bottom target 1824."""
from pathlib import Path
from fractions import Fraction as F
import json
import math

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B27 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json"
B41 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1921_shield_finite_execution_v41/data/first_failure.json"
br = json.loads(B27.read_text())
fail = json.loads(B41.read_text())
q = lambda p: tuple(F(v) for v in p[:2])
sub = lambda a, b: (a[0] - b[0], a[1] - b[1])
cross = lambda a, b: a[0] * b[1] - a[1] * b[0]
local = [q(v) for v in br["local_boundary"]]
tri = [q(v) for v in br["surfaces"][1824]["bottom_vertices"]]
witness = [tuple(F(int(c[0]), int(c[1])) for c in p) for p in fail["witness"]["domain"]]
a, b = local[1], local[2]
assert tri[1] == a
third = tri[2]
end_line_cross = cross(sub(b, a), sub(third, a))
end_line_length = math.dist(tuple(map(float, a)), tuple(map(float, b)))
target_edge_length = math.dist(tuple(map(float, a)), tuple(map(float, third)))
signed_target = [cross(sub(third, a), sub(p, a)) for p in witness]
signed_local = [cross(sub(b, a), sub(p, a)) for p in witness]
out = {"local_end_edge": [[float(x) for x in a], [float(x) for x in b]],
       "surface_1824_edge": [[float(x) for x in a], [float(x) for x in third]],
       "surface_1824_local_tw": br["surfaces"][1824]["local_tw"],
       "triangle_third_cross_against_local_edge_exact": [str(end_line_cross.numerator), str(end_line_cross.denominator)],
       "triangle_third_cross_against_local_edge_float": float(end_line_cross),
       "triangle_third_signed_perpendicular_m": float(end_line_cross) / end_line_length,
       "witness_cross_against_target_edge_float": [float(x) for x in signed_target],
       "witness_cross_against_local_edge_float": [float(x) for x in signed_local],
       "target_edge_length_m": target_edge_length,
       "local_edge_length_m": end_line_length,
       "grid_coordinate_origin": "B27 local_bridge_v3.py:20 xy() constructs local corners; :64-67 independently evaluates xy(t,w) at each grid point; binary64 results are not required to be exactly collinear in rational interpretation"}
(RUN / "data/edge_coordinate_coherence.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
