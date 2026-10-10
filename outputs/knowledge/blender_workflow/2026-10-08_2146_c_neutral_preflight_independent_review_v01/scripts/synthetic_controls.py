#!/usr/bin/env python3
"""Synthetic predicates only; this script never opens project geometry."""

import json
from geom_core import build_triangles, pair_intersection_kind, strict_aabb_separate, topology


def pair_case(points, faces, expected):
    tris = build_triangles(points, faces)
    got = "disjoint" if strict_aabb_separate(tris[0]["bbox"], tris[1]["bbox"]) else pair_intersection_kind(tris[0], tris[1], points)
    assert got == expected, (expected, got)
    return got


def topology_case(points, faces, passes):
    try:
        topology(points, faces)
        got = True
    except ValueError:
        got = False
    assert got is passes, (passes, got)
    return got


tetra_points = [(0, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2)]
tetra_faces = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
checks = {
    "tetra_closed_positive": topology_case(tetra_points, tetra_faces, True),
    "open_tetra_rejected": topology_case(tetra_points, tetra_faces[:-1], False),
    "reversed_tetra_rejected": topology_case(tetra_points, [tuple(reversed(f)) for f in tetra_faces], False),
    "duplicate_face_rejected": topology_case(tetra_points, tetra_faces + [tetra_faces[0]], False),
    "two_tetra_point_pinch_rejected": topology_case(
        tetra_points + [(2, 0, 2), (0, 2, 2), (0, 0, 4)],
        tetra_faces + [(0, 5, 4), (0, 4, 6), (0, 6, 5), (4, 5, 6)],
        False,
    ),
    "shared_edge_coplanar_legal": pair_case(
        [(0, 0, 0), (2, 0, 0), (0, 2, 0), (0, -2, 0)],
        [(0, 1, 2), (1, 0, 3)], "legal_shared_edge"
    ),
    "shared_edge_coplanar_overlap_rejected": pair_case(
        [(0, 0, 0), (2, 0, 0), (0, 2, 0), (1, 1, 0)],
        [(0, 1, 2), (1, 0, 3)], "illegal_intersection"
    ),
    "shared_vertex_only_legal": pair_case(
        [(0, 0, 0), (2, 0, 0), (0, 2, 0), (-2, 0, 0), (0, -2, 0)],
        [(0, 1, 2), (0, 3, 4)], "legal_shared_vertex"
    ),
    "shared_vertex_overlap_rejected": pair_case(
        [(0, 0, 0), (2, 0, 0), (0, 2, 0), (1, 1, 0), (1, 0, 0)],
        [(0, 1, 2), (0, 3, 4)], "illegal_intersection"
    ),
    "nonshared_coplanar_overlap_rejected": pair_case(
        [(0, 0, 0), (4, 0, 0), (0, 4, 0), (1, 1, 0), (2, 1, 0), (1, 2, 0)],
        [(0, 1, 2), (3, 4, 5)], "illegal_intersection"
    ),
    "noncoplanar_crossing_rejected": pair_case(
        [(0, 0, 0), (4, 0, 0), (0, 4, 0), (1, 1, -1), (1, 1, 1), (2, 2, 0)],
        [(0, 1, 2), (3, 4, 5)], "illegal_intersection"
    ),
    "strict_separation": pair_case(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 2), (1, 0, 2), (0, 1, 2)],
        [(0, 1, 2), (3, 4, 5)], "disjoint"
    ),
}
print(json.dumps(checks, sort_keys=True))
