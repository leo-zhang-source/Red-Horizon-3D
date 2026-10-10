"""C-owned exact integer topology and triangle-intersection predicates.

No B49 geometry module or outputs are imported here. Coordinates are integer
scaled representations of the original JSON decimal literals.
"""

from collections import defaultdict, deque
from fractions import Fraction


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def sign(x):
    return (x > 0) - (x < 0)


def build_triangles(vertices, faces):
    result = []
    for ids in faces:
        p = tuple(vertices[i] for i in ids)
        n = cross(sub(p[1], p[0]), sub(p[2], p[0]))
        if n == (0, 0, 0):
            raise ValueError(f"zero-area triangle {ids}")
        hs = []
        for i in range(3):
            a, b = p[i], p[(i + 1) % 3]
            h = cross(n, sub(b, a))
            hs.append((h, dot(h, a)))
        result.append({
            "ids": tuple(ids),
            "points": p,
            "normal": n,
            "plane": dot(n, p[0]),
            "halfspaces": hs,
            "bbox": (
                min(q[0] for q in p), max(q[0] for q in p),
                min(q[1] for q in p), max(q[1] for q in p),
                min(q[2] for q in p), max(q[2] for q in p),
            ),
        })
    return result


def strict_aabb_separate(a, b):
    return (
        a[1] < b[0] or b[1] < a[0]
        or a[3] < b[2] or b[3] < a[2]
        or a[5] < b[4] or b[5] < a[4]
    )


def allowed_point(numer, denom, common_ids, vertices):
    if not common_ids:
        return False
    if len(common_ids) == 1:
        p = vertices[common_ids[0]]
        return all(numer[k] == p[k] * denom for k in range(3))
    if len(common_ids) == 2:
        a, b = (vertices[i] for i in common_ids)
        w = tuple(numer[k] - a[k] * denom for k in range(3))
        e = sub(b, a)
        if cross(w, e) != (0, 0, 0):
            return False
        position = dot(w, e)
        return 0 <= position <= denom * dot(e, e)
    raise ValueError("duplicate triangle indices passed to pair classifier")


def segment_against_triangle(p, q, tri, common_ids, vertices):
    """Return (has_intersection, illegal) using exact segment clipping."""
    n, c = tri["normal"], tri["plane"]
    s0, s1 = dot(n, p) - c, dot(n, q) - c
    if s0 * s1 > 0:
        return False, False
    if s0 == 0 and s1 == 0:
        lo, hi = Fraction(0), Fraction(1)
        for h, k in tri["halfspaces"]:
            g0, g1 = dot(h, p) - k, dot(h, q) - k
            if g0 < 0 and g1 < 0:
                return False, False
            if g0 < 0 <= g1:
                lo = max(lo, Fraction(g0, g0 - g1))
            elif g1 < 0 <= g0:
                hi = min(hi, Fraction(g0, g0 - g1))
            if lo > hi:
                return False, False
        for t in (lo, hi):
            num, den = t.numerator, t.denominator
            point = tuple(p[k] * (den - num) + q[k] * num for k in range(3))
            if not allowed_point(point, den, common_ids, vertices):
                return True, True
        return True, False

    den, num = s0 - s1, s0
    if den < 0:
        den, num = -den, -num
    if num < 0 or num > den:
        return False, False
    point = tuple(p[k] * (den - num) + q[k] * num for k in range(3))
    if any(dot(h, point) < k * den for h, k in tri["halfspaces"]):
        return False, False
    return True, not allowed_point(point, den, common_ids, vertices)


def pair_intersection_kind(a, b, vertices):
    """Classify exact within-mesh intersections after strict AABB early rejection."""
    common = tuple(sorted(set(a["ids"]) & set(b["ids"])))
    if len(common) == 3:
        return "illegal_duplicate"
    # A triangle wholly to one side of the other's plane cannot intersect.
    for first, second in ((a, b), (b, a)):
        signs = [sign(dot(first["normal"], p) - first["plane"]) for p in second["points"]]
        if all(s > 0 for s in signs) or all(s < 0 for s in signs):
            return "disjoint"
    found = False
    for first, second in ((a, b), (b, a)):
        points = first["points"]
        for i in range(3):
            hit, illegal = segment_against_triangle(
                points[i], points[(i + 1) % 3], second, common, vertices
            )
            if illegal:
                return "illegal_intersection"
            found |= hit
    if not found:
        return "disjoint"
    if len(common) == 2:
        return "legal_shared_edge"
    if len(common) == 1:
        return "legal_shared_vertex"
    return "illegal_intersection"


def topology(vertices, faces):
    """Check closed oriented two-manifold links and return component volumes."""
    nv = len(vertices)
    if len(set(vertices)) != nv:
        raise ValueError("exact duplicate vertex coordinates")
    faces = [tuple(f) for f in faces]
    if len({tuple(sorted(f)) for f in faces}) != len(faces):
        raise ValueError("duplicate triangle vertex set")
    if any(len(f) != 3 or len(set(f)) != 3 or any(not isinstance(i, int) or i < 0 or i >= nv for i in f) for f in faces):
        raise ValueError("invalid triangle indices")
    used = {i for f in faces for i in f}
    if len(used) != nv:
        raise ValueError("unused vertices")
    tris = build_triangles(vertices, faces)
    edges = defaultdict(list)
    incident = defaultdict(list)
    links = defaultdict(lambda: defaultdict(list))
    for fi, (a, b, c) in enumerate(faces):
        for x, y in ((a, b), (b, c), (c, a)):
            key = (min(x, y), max(x, y))
            edges[key].append((fi, 1 if x < y else -1))
        for v, x, y in ((a, b, c), (b, c, a), (c, a, b)):
            incident[v].append(fi)
            links[v][x].append(y)
            links[v][y].append(x)
    if any(len(rows) != 2 for rows in edges.values()):
        raise ValueError("boundary or nonmanifold edge")
    if any(rows[0][1] + rows[1][1] != 0 for rows in edges.values()):
        raise ValueError("inconsistent edge orientation")
    for v, graph in links.items():
        if any(len(neighbors) != 2 for neighbors in graph.values()):
            raise ValueError(f"non-cycle vertex link at {v}")
        seen, queue = set(), deque([next(iter(graph))])
        while queue:
            cur = queue.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            queue.extend(graph[cur])
        if len(seen) != len(graph) or len(incident[v]) != len(graph):
            raise ValueError(f"disconnected vertex link at {v}")
    face_graph = [[] for _ in faces]
    for rows in edges.values():
        i, j = rows[0][0], rows[1][0]
        face_graph[i].append(j)
        face_graph[j].append(i)
    seen, components = set(), []
    for start in range(len(faces)):
        if start in seen:
            continue
        queue, group = deque([start]), []
        while queue:
            fi = queue.popleft()
            if fi in seen:
                continue
            seen.add(fi)
            group.append(fi)
            queue.extend(face_graph[fi])
        vol6 = sum(dot(tris[i]["points"][0], tris[i]["normal"]) for i in group)
        if vol6 <= 0:
            raise ValueError(f"nonpositive oriented volume at face {min(group)}")
        components.append({"first_triangle": min(group), "face_count": len(group), "volume6_scaled": vol6})
    return tris, {"vertex_count": nv, "triangle_count": len(faces), "edge_count": len(edges), "component_count": len(components), "components": components}
