"""C exhaustive sampled exterior audit, independently enumerated and exact SAT."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data/external_audit.json"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json"
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42/data/pose_index.json"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/data/external_samples.json"
MANIFEST = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2011_main_physical_checks_plan_v24/data/module_manifest.json"


def minus(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross3(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def dot3(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def strict_separator(axis, a, b):
    if axis == (0, 0, 0):
        return False
    pa = [dot3(axis, p) for p in a]
    pb = [dot3(axis, p) for p in b]
    return max(pa) < min(pb) or max(pb) < min(pa)


def exact_separated(a, b):
    """Integer separating-axis theorem; boundary contact is non-separated."""
    ae = [minus(a[(i+1)%3], a[i]) for i in range(3)]
    be = [minus(b[(i+1)%3], b[i]) for i in range(3)]
    an = cross3(ae[0], ae[1])
    bn = cross3(be[0], be[1])
    if an == (0,0,0) or bn == (0,0,0):
        return None
    if strict_separator(an, a, b) or strict_separator(bn, a, b):
        return True
    for edge_a in ae:
        for edge_b in be:
            if strict_separator(cross3(edge_a, edge_b), a, b):
                return True
    # In-plane edge normals are required when the triangles are coplanar.
    for edge in ae:
        if strict_separator(cross3(an, edge), a, b):
            return True
    for edge in be:
        if strict_separator(cross3(bn, edge), a, b):
            return True
    return False


_base = ((0,0,0), (4,0,0), (0,4,0))
assert exact_separated(_base, ((1,1,-1), (1,1,1), (2,1,0))) is False
assert exact_separated(_base, ((0,0,1), (4,0,1), (0,4,1))) is True
assert exact_separated(_base, ((5,5,0), (6,5,0), (5,6,0))) is True
assert exact_separated(_base, ((4,0,0), (5,0,0), (4,1,0))) is False
assert exact_separated(_base, ((0,0,1), (4,0,1), (0,4,1))) is True
assert exact_separated(_base, ((0,0,0), (0,0,0), (0,0,0))) is None


def mesh_array(mesh, vertex_key):
    vertices = np.asarray(mesh[vertex_key], dtype=np.float64)
    return vertices[np.asarray(mesh["triangles"], dtype=np.int32)]


def max_binary_denominator(meshes, vertex_key):
    out = 1
    for mesh in meshes:
        for p in mesh[vertex_key]:
            for v in p:
                out = max(out, float(v).as_integer_ratio()[1])
    return out


def integer_triangle(triangle, denominator):
    out = []
    for p in triangle:
        row = []
        for v in p:
            n, d = float(v).as_integer_ratio()
            assert denominator % d == 0
            row.append(n * (denominator // d))
        out.append(tuple(row))
    return tuple(out)


geometry = json.loads(B38.read_text())
owned = set(json.loads(MANIFEST.read_text())["owned_ids"])
external = {n: d for n, d in geometry["candidate"].items() if n not in owned and d["type"] == "MESH"}
assert not set(external).intersection(geometry["restored"])
external.update({n: d for n, d in geometry["restored"].items() if d["type"] == "MESH"})
pose_index = json.loads(B42.read_text())
author = json.loads(B43.read_text())
author_checks = {(r["pose"], r["part"]): r for r in author["checks"]}

# Select one common exact power-of-two scale for every frozen world coordinate.
scale = max_binary_denominator(external.values(), "vertices")
for row in pose_index:
    objects = json.loads((ROOT / row["path"]).read_text())["objects"]
    scale = max(scale, max_binary_denominator((d for d in objects.values() if d["type"] == "MESH"), "world_vertices"))
assert scale & (scale - 1) == 0

records = []
for name, mesh in external.items():
    triangles = mesh_array(mesh, "vertices")
    mn, mx = triangles.min(axis=1), triangles.max(axis=1)
    records.append((name, triangles, mn, mx, mn.min(axis=0), mx.max(axis=0)))

rows = []
conflicts = []
unknown = []
total_pairs = 0
pair_count_parity = 0
for pose_row in pose_index:
    pose_id = pose_row["index"]
    objects = json.loads((ROOT / pose_row["path"]).read_text())["objects"]
    assert set(objects) == owned
    for part in sorted(owned):
        mesh = objects[part]
        if mesh["type"] != "MESH":
            continue
        triangles = mesh_array(mesh, "world_vertices")
        lo, hi = triangles.min(axis=1), triangles.max(axis=1)
        whole_lo, whole_hi = lo.min(axis=0), hi.max(axis=0)
        pairs = 0
        for neighbor, ext_tris, ext_lo, ext_hi, ext_whole_lo, ext_whole_hi in records:
            if np.any(whole_hi < ext_whole_lo) or np.any(ext_whole_hi < whole_lo):
                continue
            for start in range(0, len(ext_tris), 128):
                stop = min(start + 128, len(ext_tris))
                # Strictly disjoint AABBs are the only broad-phase exclusions.
                candidate = np.all(lo[:, None, :] <= ext_hi[None, start:stop, :], axis=2)
                candidate &= np.all(ext_lo[None, start:stop, :] <= hi[:, None, :], axis=2)
                ixs, rel = np.where(candidate)
                pairs += len(ixs)
                for i, j0 in zip(ixs, rel):
                    j = int(j0) + start
                    a = integer_triangle(triangles[int(i)], scale)
                    b = integer_triangle(ext_tris[j], scale)
                    separated = exact_separated(a, b)
                    if separated is None:
                        unknown.append([pose_id, part, neighbor, int(i), j])
                    elif not separated:
                        conflicts.append([pose_id, part, neighbor, int(i), j])
        total_pairs += pairs
        author_row = author_checks[(pose_id, part)]
        pair_count_parity += pairs == author_row["triangle_pairs"]
        rows.append({"pose": pose_id, "part": part, "candidates": pairs, "author_count_equal": pairs == author_row["triangle_pairs"]})
    if pose_id % 10 == 0:
        print("pose", pose_id, "rows", len(rows), "pairs", total_pairs, "nonseparated", len(conflicts), "unknown", len(unknown), flush=True)

result = {
    "pose_count": len(pose_index),
    "owned_mesh_checks": len(rows),
    "external_meshes": len(records),
    "external_triangles": sum(len(r[1]) for r in records),
    "exact_coordinate_scale": str(scale),
    "candidate_pairs": total_pairs,
    "author_candidate_counts_equal": pair_count_parity,
    "conflicts": conflicts,
    "degenerate_unknown": unknown,
    "scope": "Actual B42 world triangles against all frozen current non-owned and restored external meshes at 117 discrete poses; strict AABB broad-phase and independent exact integer SAT; contact counts as nonseparated; no solid containment or continuous bound",
}
OUT.write_text(json.dumps(result, indent=2))
print(json.dumps({k: v for k, v in result.items() if k not in ("conflicts", "degenerate_unknown")}, indent=2), flush=True)
assert len(rows) == 2574 and len(records) == 1857 and result["external_triangles"] == 96573
assert not conflicts and not unknown and pair_count_parity == len(rows)
