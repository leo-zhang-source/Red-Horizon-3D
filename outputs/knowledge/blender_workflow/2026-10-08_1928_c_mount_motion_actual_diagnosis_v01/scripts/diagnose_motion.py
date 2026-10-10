"""Independent, read-only numerical decomposition of B38's frozen motion records."""
from pathlib import Path
import hashlib
import json
import math

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"

def read(path):
    return json.loads(path.read_text())

fixed_path = B / "data/fixed_handoff.json"
assert hashlib.sha256(fixed_path.read_bytes()).hexdigest() == "8f7b40be1cd40993c8d85e40c61522b8ba1afa172dc36f8c79375b6967f5a44d"
fixed = read(fixed_path)
hash_errors = []
for entry in fixed["files"] + fixed["inputs"]:
    path = ROOT / entry["path"]
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        hash_errors.append(entry["path"])
assert not hash_errors, hash_errors

dispatch = read(B / "data/dispatch.json")
manifest = read(ROOT / dispatch["module_manifest"]["path"])
params = read(ROOT / dispatch["parameters"]["path"])
geometry = read(B / "data/actual_geometry_r3.json")["candidate"]
poses = read(B / "data/actual_pose_matrices_r3.json")
owned = manifest["roots"] + manifest["support_geometry_ids"] + manifest["body_rigid_only_ids"]
names = [n for n in owned if geometry[n]["type"] == "MESH"]

def shift(xyz):
    m = np.eye(4)
    m[:3, 3] = xyz
    return m

def orientation(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    r = np.eye(4)
    if axis == "z":
        r[:2, :2] = [[c, -s], [s, c]]
    else:
        r[1:3, 1:3] = [[c, -s], [s, c]]
    return r

def about(point, axis, degrees):
    p = np.array(point, dtype=np.float64)
    return shift(p) @ orientation(axis, degrees) @ shift(-p)

def apply(matrix, vertices):
    v = np.asarray(vertices, dtype=np.float64)
    return v @ matrix[:3, :3].T + matrix[:3, 3]

def peak(delta):
    ind = np.unravel_index(np.abs(delta).argmax(), delta.shape)
    return {"max_component_m": float(abs(delta[ind])), "vertex": int(ind[0]), "axis": "xyz"[ind[1]], "signed_m": float(delta[ind])}

groups = {"pitch": [], "yaw": [], "fixed": []}
for n in names:
    parent = geometry[n]["parent"]
    group = {"B14.laser.pitch": "pitch", "B14.laser.yaw": "yaw", "B14.laser.platform": "fixed"}[parent]
    groups[group].append(n)
assert {k: len(v) for k, v in groups.items()} == {"pitch": 13, "yaw": 5, "fixed": 4}
summary = {k: {"peak": None, "over_1e4": 0} for k in ["total", "pose_matrix", "neutral_world"]}
records = []
root_records = []
for row in poses:
    yaw = about(params["roots"]["yaw"], "z", row["yaw"])
    pitch = about(params["roots"]["pitch"], "x", -row["pitch"])
    for group, root_name, transform in [("yaw", "B14.laser.yaw", yaw), ("pitch", "B14.laser.pitch", yaw @ pitch)]:
        actual_root = np.asarray(row["matrices"][root_name], dtype=np.float64)
        neutral_root = np.asarray(geometry[root_name]["matrix"], dtype=np.float64)
        predicted_root = transform @ neutral_root
        delta = actual_root - predicted_root
        root_records.append({"group": group, "yaw": row["yaw"], "pitch": row["pitch"],
                             "translation_max_m": float(np.max(np.abs(delta[:3, 3]))),
                             "linear_entry_max": float(np.max(np.abs(delta[:3, :3]))),
                             "translation_delta": [float(v) for v in delta[:3, 3]]})
    for group, nlist in groups.items():
        reference_transform = np.eye(4) if group == "fixed" else yaw @ pitch if group == "pitch" else yaw
        for n in nlist:
            item = geometry[n]
            local = item["local_vertices"]
            neutral_exported = item["vertices"]
            neutral_matrix = np.asarray(item["evaluated_matrix"], dtype=np.float64)
            pose_matrix = np.asarray(row["matrices"][n], dtype=np.float64)
            actual = apply(pose_matrix, local)
            ideal_neutral_matrix = apply(reference_transform @ neutral_matrix, local)
            ideal_exported = apply(reference_transform, neutral_exported)
            if group == "fixed":
                parent_chain_error = 0.0
            else:
                parent_name = "B14.laser.pitch" if group == "pitch" else "B14.laser.yaw"
                parent_pose = np.asarray(row["matrices"][parent_name], dtype=np.float64)
                parent_neutral = np.asarray(geometry[parent_name]["matrix"], dtype=np.float64)
                via_actual_parent = apply(parent_pose @ np.linalg.inv(parent_neutral) @ neutral_matrix, local)
                parent_chain_error = float(np.max(np.abs(actual - via_actual_parent)))
            components = {
                "total": peak(actual - ideal_exported),
                "pose_matrix": peak(actual - ideal_neutral_matrix),
                "neutral_world": peak(ideal_neutral_matrix - ideal_exported),
            }
            record = {"object": n, "group": group, "yaw": row["yaw"], "pitch": row["pitch"], "components": components,
                      "pose_matrix_entry_max": float(np.max(np.abs(pose_matrix - reference_transform @ neutral_matrix))),
                      "actual_parent_chain_residual_m": parent_chain_error}
            records.append(record)
            for key, datum in components.items():
                value = datum["max_component_m"]
                if value > 0.0001:
                    summary[key]["over_1e4"] += 1
                if summary[key]["peak"] is None or value > summary[key]["peak"]["components"][key]["max_component_m"]:
                    summary[key]["peak"] = record

expected = len(poses) * len(names)
assert len(poses) == 117 and len(records) == expected
worst = summary["total"]["peak"]
for rec in records:
    if rec["object"] == worst["object"] and rec["yaw"] == worst["yaw"] and rec["pitch"] == worst["pitch"]:
        worst = rec
        break
group_counts = {g: {"comparisons": sum(r["group"] == g for r in records), "over_1e4": sum(r["group"] == g and r["components"]["total"]["max_component_m"] > 0.0001 for r in records)} for g in groups}
def exact_float32(values):
    a = np.asarray(values, dtype=np.float64)
    return bool(np.array_equal(a, a.astype(np.float32).astype(np.float64)))

precision = {"all_pose_matrix_entries_exact_float32": all(exact_float32(row["matrices"][n]) for row in poses for n in owned),
             "all_neutral_world_vertices_exact_float32": all(exact_float32(geometry[n]["vertices"]) for n in names),
             "all_local_vertices_exact_float32": all(exact_float32(geometry[n]["local_vertices"]) for n in names)}
root_summary = {g: max((r for r in root_records if r["group"] == g), key=lambda r: r["translation_max_m"]) for g in ["yaw", "pitch"]}
pose_summary = []
for row in poses:
    subset = [r for r in records if r["yaw"] == row["yaw"] and r["pitch"] == row["pitch"]]
    pose_summary.append({"yaw": row["yaw"], "pitch": row["pitch"],
                         "max_total_m": max(r["components"]["total"]["max_component_m"] for r in subset),
                         "over_1e4": sum(r["components"]["total"]["max_component_m"] > 0.0001 for r in subset)})
out = {"frozen_verified": {"files": len(fixed["files"]), "inputs": len(fixed["inputs"]), "differences": hash_errors},
       "pose_count": len(poses), "mesh_count": len(names), "comparison_count": len(records),
       "group_counts": group_counts, "summary": summary, "worst_total": worst,
       "precision": precision,
       "root_summary": root_summary, "root_records": root_records, "pose_summary": pose_summary,
       "parent_chain_max_residual_m": max(r["actual_parent_chain_residual_m"] for r in records),
       "definitions": {"total": "saved evaluated pose matrix * local vertex minus double-precision ideal rotation * saved neutral world vertex",
                       "pose_matrix": "saved evaluated pose matrix * local vertex minus double-precision ideal rotation * saved neutral evaluated matrix * local vertex",
                       "neutral_world": "double-precision ideal rotation * (saved neutral evaluated matrix * local vertex minus saved neutral world vertex)"}}
(RUN / "data/independent_motion_decomposition.json").write_text(json.dumps(out, indent=2))
print(json.dumps({"frozen_verified": out["frozen_verified"], "group_counts": group_counts,
                  "summary_peaks": {k: {"object": v["peak"]["object"], "yaw": v["peak"]["yaw"], "pitch": v["peak"]["pitch"], "value": v["peak"]["components"][k]["max_component_m"], "count_over": v["over_1e4"]} for k, v in summary.items()},
                  "root_summary": root_summary,
                  "worst": worst}, indent=2))
