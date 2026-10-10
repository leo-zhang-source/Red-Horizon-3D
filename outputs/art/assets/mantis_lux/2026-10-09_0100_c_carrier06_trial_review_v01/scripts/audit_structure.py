"""C carrier06 structural audit of independently reopened Blender meshes."""
import json
import math
from collections import Counter, defaultdict, deque
from pathlib import Path
RUN = Path(__file__).resolve().parent.parent
actual = json.loads((RUN / "data/actual_scene.json").read_text())
TARGET = "B16.core.contact.carrier.06"

def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def face_key(raw, face):
    ordered = [tuple(raw["vertices"][i]) for i in face["vertices"]]
    rotations = [tuple(ordered[i:] + ordered[:i]) for i in range(len(ordered))]
    return (min(rotations), face["material"], face["smooth"])


def edge_key(a, b):
    return tuple(sorted((tuple(a), tuple(b))))


def region_boundary(raw, polygon_indices):
    counts = Counter()
    for i in polygon_indices:
        face = raw["polygons"][i]
        coords = [raw["vertices"][j] for j in face["vertices"]]
        for a, b in zip(coords, coords[1:] + coords[:1]):
            counts[edge_key(a, b)] += 1
    return {edge for edge, n in counts.items() if n == 1}, max(counts.values(), default=0)


def tri_xyz(geometry, tri):
    return [geometry["vertices"][j] for j in tri["vertices"]]


def triangle_normal(xyz):
    n = cross(sub(xyz[1], xyz[0]), sub(xyz[2], xyz[0]))
    magnitude = norm(n)
    return tuple(v / magnitude for v in n) if magnitude else None


def normal_variation(geometry, polygon_ids):
    selected = [(i, t) for i, t in enumerate(geometry["triangles"]) if t["polygon"] in polygon_ids]
    edge_uses = defaultdict(list)
    normals = {}
    for i, tri in selected:
        normals[i] = triangle_normal(tri_xyz(geometry, tri))
        ids = tri["vertices"]
        for a, b in zip(ids, ids[1:] + ids[:1]):
            edge_uses[tuple(sorted((a, b)))].append(i)
    angles = []
    for uses in edge_uses.values():
        if len(uses) == 2:
            n0, n1 = normals[uses[0]], normals[uses[1]]
            angles.append(math.degrees(math.acos(max(-1.0, min(1.0, dot(n0, n1))))))
    return {"triangles": len(selected), "internal_edges": len(angles), "max_angle_degrees": max(angles, default=None), "over_20_degrees": sum(v > 20 for v in angles)}


def topology(geometry):
    vertices = geometry["vertices"]
    triangles = geometry["triangles"]
    edges = defaultdict(list)
    graph = {i: set() for i in range(len(vertices))}
    areas = []
    face_ids = Counter()
    ref = vertices[0]
    volume = 0.0
    for tri in triangles:
        ids = tri["vertices"]
        xyz = [vertices[i] for i in ids]
        v1, v2 = sub(xyz[1], xyz[0]), sub(xyz[2], xyz[0])
        areas.append(norm(cross(v1, v2)) / 2)
        volume += dot(sub(xyz[0], ref), cross(sub(xyz[1], ref), sub(xyz[2], ref))) / 6
        face_ids[tuple(sorted(ids))] += 1
        for a, b in zip(ids, ids[1:] + ids[:1]):
            edges[tuple(sorted((a, b)))].append((a, b))
            graph[a].add(b)
            graph[b].add(a)
    pending = set(graph)
    components = []
    while pending:
        stack = [next(iter(pending))]
        seen = set()
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(graph[node] - seen)
        pending -= seen
        components.append(len(seen))
    return {"vertices": len(vertices), "triangles": len(triangles), "nonmanifold_edges": sum(len(v) != 2 for v in edges.values()), "orientation_errors": sum(len(v) == 2 and v[0] != v[1][::-1] for v in edges.values()), "degenerate_triangles": sum(area <= 1e-8 for area in areas), "duplicate_triangles": sum(n - 1 for n in face_ids.values() if n > 1), "components": components, "signed_volume_m3": volume}



old=actual["source_targets"][TARGET]
new=actual["candidate_targets"][TARGET]
topo=topology(new["evaluated"])
source_topo=topology(old["evaluated"])
raw=new["raw"]
checks={
 "one_closed_oriented_positive_solid":topo["nonmanifold_edges"]==0 and topo["orientation_errors"]==0 and topo["degenerate_triangles"]==0 and topo["duplicate_triangles"]==0 and len(topo["components"])==1 and topo["signed_volume_m3"]>0,
 "source_candidate_bytes_unchanged":actual["source_sha_before"]==actual["source_sha_after"] and actual["candidate_sha_before"]==actual["candidate_sha_after"],
 "1942_non_targets_exact":actual["non_target_count"]==1942 and not actual["changed_non_targets"],
 "target_object_nonmesh_exact":actual["source_snapshot"]["target_properties"]==actual["candidate_snapshot"]["target_properties"],
 "materials_worlds_presentation_exact":all(actual["source_snapshot"][k]==actual["candidate_snapshot"][k] for k in ("materials","worlds","scene_settings")),
 "target_material_names_exact":old["raw"]["materials"]==raw["materials"],
 "all_target_faces_valid_material":all(0<=face["material"]<len(raw["materials"]) for face in raw["polygons"]),
 "scene_object_count_exact":actual["candidate_snapshot"]["counts"]["objects"]==1943,
}
result={"checks":checks,"passed":all(checks.values()),"source_topology":source_topo,"candidate_topology":topo,"source_mesh_counts":[len(old["evaluated"]["vertices"]),len(old["evaluated"]["triangles"])],"candidate_mesh_counts":[len(new["evaluated"]["vertices"]),len(new["evaluated"]["triangles"])],"source_materials":old["raw"]["materials"],"candidate_materials":raw["materials"]}
(RUN/"data/structure_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result))
raise SystemExit(0 if result["passed"] else 1)
