#!/usr/bin/env python3
"""One bounded, read-only independent B49 neutral geometry verification."""

import argparse
import hashlib
import json
import time
from fractions import Fraction
from pathlib import Path

from geom_core import pair_intersection_kind, strict_aabb_separate, topology


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
B31 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31"
B47 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def binary_exponent(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"non-numeric coordinate {type(value).__name__}")
    if isinstance(value, int):
        return 0
    den = value.as_integer_ratio()[1]
    if den & (den - 1):
        raise ValueError("nonbinary float denominator")
    return den.bit_length() - 1


def scaled(value, exponent):
    if isinstance(value, int):
        return value << exponent
    n, d = value.as_integer_ratio()
    s = 1 << exponent
    if s % d:
        raise ValueError("global scale does not hold coordinate exactly")
    return n * (s // d)


def scale_points(values, exponent):
    return [tuple(scaled(x, exponent) for x in row) for row in values]


def serial_fraction(numer, denom):
    return str(Fraction(numer, denom))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registration", required=True)
    args = parser.parse_args()
    reg_path = Path(args.registration).resolve()
    registration = read(reg_path)
    if registration["mode"] != "one_actual_pure_json_independent_review":
        raise ValueError("registration mode mismatch")
    start = time.monotonic()
    deadline = start + registration["worker_seconds"]

    def tick():
        if time.monotonic() >= deadline:
            raise TimeoutError("worker deadline includes all reading, geometry and output")

    paths = {row["name"]: ROOT / row["path"] for row in registration["inputs"]}
    for row in registration["inputs"]:
        tick()
        if sha(paths[row["name"]]) != row["sha256"]:
            raise ValueError(f"input SHA changed: {row['name']}")
    actual = read(paths["B38_actual_geometry"])["candidate"]
    original = read(paths["B31_full_actual_geometry"])["current"]
    manifest = read(paths["B38_scene_manifest"])["owned_objects"]
    licenses = read(paths["B38_internal_joint_scope"])["licenses"]
    g0_rows = read(paths["B47_G0_reference_map"])["licenses"]
    if len(licenses) != 10 or len(g0_rows) != 10:
        raise ValueError("license count mismatch")
    if any(g0_rows[i]["original_license"] != licenses[i] for i in range(10)):
        raise ValueError("G0 map modified an original license")
    references = sorted({row["raw_reference"]["object"] for row in licenses})
    candidates = sorted(name for name, row in manifest.items() if row["type"] == "MESH")
    if len(references) != 4 or len(candidates) != 22:
        raise ValueError("frozen mesh scope mismatch")
    if any(name not in actual for name in candidates + references):
        raise ValueError("candidate object missing")
    if any(name not in original for name in references):
        raise ValueError("reference object missing")
    if any(row["raw_reference"]["translation"] != [0, -16, -14] for row in licenses):
        raise ValueError("original translation mismatch")
    if any(manifest[name]["parent"] != ("B14.laser.pitch" if "trunnion" in name else "B14.laser.yaw") for name in references):
        raise ValueError("reference parent mismatch")
    tick()

    scope = [("candidate", name, actual[name]) for name in candidates]
    scope += [("reference_original_world", name, original[name]) for name in references]
    exponent = max(binary_exponent(value) for _, _, mesh in scope for point in mesh["vertices"] for value in point)
    scale = 1 << exponent
    coordinates = []
    for name in references:
        a = original[name]
        b = actual[name]
        if len(a["vertices"]) != len(b["vertices"]) or a["triangles"] != b["triangles"]:
            raise ValueError(f"ordered source index mismatch: {name}")
        source_points = scale_points(a["vertices"], exponent)
        target_points = scale_points(b["vertices"], exponent)
        translation = (0, -16 * scale, -14 * scale)
        max_component = 0
        worst = None
        for i, (p, q) in enumerate(zip(source_points, target_points)):
            diffs = tuple(q[k] - p[k] - translation[k] for k in range(3))
            for axis, value in enumerate(diffs):
                if abs(value) > max_component:
                    max_component, worst = abs(value), {"vertex": i, "axis": axis, "difference": serial_fraction(value, scale)}
        if max_component * 10000 > scale:
            raise ValueError(f"reference representation bound exceeded: {name}, {worst}")
        coordinates.append({
            "object": name,
            "vertex_count": len(source_points),
            "ordered_triangle_count": len(a["triangles"]),
            "max_coordinate_difference": serial_fraction(max_component, scale),
            "worst": worst,
            "within_original_1e_4_bound": True,
        })
    result = {
        "mode": "C_independent_exact_binary64_neutral_review",
        "status": "in_progress",
        "fixed_input_scale_power2": exponent,
        "candidate_scope": candidates,
        "reference_scope": references,
        "coordinate_checks": coordinates,
        "mesh_checks": [],
        "total_possible_pairs": 0,
        "total_aabb_separated": 0,
        "total_narrow_pairs": 0,
        "global_cells_used": 0,
        "first_failure": None,
        "unperformed": [],
    }
    out = RUN / "data/independent_result.json"

    def save():
        result["seconds"] = time.monotonic() - start
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")

    try:
        for index, (dataset, name, mesh) in enumerate(scope):
            tick()
            points = scale_points(mesh["vertices"], exponent)
            faces = mesh["triangles"]
            tris, topo = topology(points, faces)
            result["global_cells_used"] += len(tris)
            if result["global_cells_used"] > registration["max_cells"]:
                raise ValueError("global cell cap exceeded")
            counts = {"possible_pairs": 0, "aabb_separated": 0, "narrow_pairs": 0,
                      "disjoint": 0, "legal_shared_edge": 0, "legal_shared_vertex": 0}
            for i, tri_a in enumerate(tris):
                if i % 16 == 0:
                    tick()
                for j in range(i + 1, len(tris)):
                    counts["possible_pairs"] += 1
                    if strict_aabb_separate(tri_a["bbox"], tris[j]["bbox"]):
                        counts["aabb_separated"] += 1
                        continue
                    counts["narrow_pairs"] += 1
                    result["total_narrow_pairs"] += 1
                    if result["total_narrow_pairs"] > registration["max_narrow_pairs"]:
                        raise ValueError("global narrow pair cap exceeded")
                    if counts["narrow_pairs"] % 64 == 0:
                        tick()
                    kind = pair_intersection_kind(tri_a, tris[j], points)
                    if kind not in ("disjoint", "legal_shared_edge", "legal_shared_vertex"):
                        result["first_failure"] = {"dataset": dataset, "object": name,
                            "triangle_i": i, "triangle_j": j, "kind": kind,
                            "face_i": tri_a["ids"], "face_j": tris[j]["ids"]}
                        raise ValueError("illegal or unclassified self intersection")
                    counts[kind] += 1
            result["total_possible_pairs"] += counts["possible_pairs"]
            result["total_aabb_separated"] += counts["aabb_separated"]
            comp = [{**row, "oriented_volume6": serial_fraction(row["volume6_scaled"], scale ** 3)} for row in topo["components"]]
            topo["components"] = [{k: v for k, v in row.items() if k != "volume6_scaled"} for row in comp]
            result["mesh_checks"].append({"dataset": dataset, "object": name, **topo, **counts})
            save()
        tick()
        result["status"] = "complete_independent_single_mesh_review"
        save()
        tick()  # The final result write is inside the same 270 s worker gate.
        result["worker_final_gate_seconds"] = time.monotonic() - start
        save()
        tick()  # A second write cannot silently overrun the gate either.
    except BaseException as exc:
        result["status"] = "failed_or_unverified"
        if result["first_failure"] is None:
            result["first_failure"] = {"reason": repr(exc)}
        result["unperformed"] = [{"dataset": d, "object": n} for d, n, _ in scope[len(result["mesh_checks"]):]]
        save()
        raise
    print(json.dumps({"status": result["status"], "meshes": len(result["mesh_checks"]),
        "possible_pairs": result["total_possible_pairs"], "narrow_pairs": result["total_narrow_pairs"],
        "seconds": result["seconds"]}))


if __name__ == "__main__":
    main()
