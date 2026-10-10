"""Independent read-only recomputation of B42's fixed pose records."""
from pathlib import Path
import hashlib
import json
import math

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"

def read(path):
    return json.loads(path.read_text())

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

assert digest(B42 / "data/fixed_handoff.json") == "fbefda77e05e6c5eb3ca8d13dedcc5f19411355b9bc02044679bca51109537fa"
packet = read(B42 / "data/fixed_handoff.json")
assert len(packet["files"]) == 150 and len(packet["inputs"]) == 190
path_hashes = {}
bad = []
for entry in packet["files"] + packet["inputs"]:
    p = ROOT / entry["path"]
    if entry["path"] not in path_hashes:
        path_hashes[entry["path"]] = digest(p) if p.is_file() else None
    if path_hashes[entry["path"]] != entry["sha256"]:
        bad.append(entry["path"])
assert not bad, bad
assert digest(B38 / "workfiles/main_mount_correction2.blend") == "fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a"

dispatch = read(B38 / "data/dispatch.json")
manifest = read(ROOT / dispatch["module_manifest"]["path"])
owned = manifest["roots"] + manifest["support_geometry_ids"] + manifest["body_rigid_only_ids"]
neutral_b38 = read(B38 / "data/actual_geometry_r3.json")["candidate"]
neutral_b42 = read(B42 / "data/neutral_actual.json")
old_poses = read(B38 / "data/actual_pose_matrices_r3.json")
pose_index = read(B42 / "data/pose_index.json")
neutral_channels = read(B42 / "data/original_root_channels.json")
snapshot_old = read(B38 / "data/reopened_snapshot_r3.json")
snapshot_b42 = read(B42 / "data/neutral_snapshot.json")
assert snapshot_old == snapshot_b42
assert len(pose_index) == len(old_poses) == 117
assert sorted(x["index"] for x in pose_index) == list(range(117))
assert {x["yaw"] for x in pose_index} == {-25, -20, -15, -12.5, -10, -5, 0, 5, 10, 12.5, 15, 20, 25}
assert {x["pitch"] for x in pose_index} == {0, 2.5, 5, 7.5, 10, 12.5, 15, 17.5, 20}
assert len({(x["yaw"], x["pitch"]) for x in pose_index}) == 117
groups = {"pitch": [], "yaw": [], "fixed": []}
for n in owned:
    q = neutral_b42[n]
    z = neutral_b38[n]
    assert q["type"] == z["type"] and q["parent"] == z["parent"]
    assert q["evaluated_matrix"] == z.get("evaluated_matrix", z["matrix"])
    if q["type"] == "MESH":
        assert q["local_vertices"] == z["local_vertices"]
        assert q["world_vertices"] == z["vertices"]
        assert q["triangles"] == z["triangles"]
        groups[{"B14.laser.pitch": "pitch", "B14.laser.yaw": "yaw", "B14.laser.platform": "fixed"}[q["parent"]]].append(n)
assert {k: len(v) for k, v in groups.items()} == {"pitch": 13, "yaw": 5, "fixed": 4}

def translation(v):
    m = np.eye(4, dtype=np.float64)
    m[:3, 3] = v
    return m

def rotation(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float64)
    if axis == "z":
        m[:2, :2] = [[c, -s], [s, c]]
    else:
        m[1:3, 1:3] = [[c, -s], [s, c]]
    return m

def around(pivot, axis, degrees):
    p = np.asarray(pivot, dtype=np.float64)
    return translation(p) @ rotation(axis, degrees) @ translation(-p)

def apply(m, vertices):
    a = np.asarray(vertices, dtype=np.float64)
    return a @ m[:3, :3].T + m[:3, 3]

def metric(delta):
    component = np.abs(delta)
    i = np.unravel_index(component.argmax(), component.shape)
    distances = np.linalg.norm(delta, axis=1)
    return {"coordinate_m": float(component[i]), "distance_m": float(distances.max()),
            "vertex": int(i[0]), "axis": "xyz"[i[1]], "signed_m": float(delta[i])}

keys = ["actual_world", "matrix_world", "pose_matrix_chain", "neutral_world_chain", "world_extraction", "old_B38_matrix"]
summary = {k: {"coordinate_m": -1.0, "distance_m": -1.0, "over_1e4": 0} for k in keys}
group_counts = {k: {"comparisons": 0, "actual_world_over_1e4": 0} for k in groups}
pose_summaries = []
root_peak = {n: 0.0 for n in manifest["roots"]}
parent_issues = []
root_channel_issues = []
geometry_issues = []
protected_author_flags = []
old_over_records = []
for ix, entry in enumerate(pose_index):
    assert entry["index"] == ix
    assert entry["yaw"] == old_poses[ix]["yaw"] and entry["pitch"] == old_poses[ix]["pitch"]
    path = ROOT / entry["path"]
    assert digest(path) == entry["sha256"]
    pose = read(path)
    assert pose["index"] == ix and pose["yaw"] == entry["yaw"] and pose["pitch"] == entry["pitch"]
    assert set(pose["objects"]) == set(owned)
    protected_author_flags.extend((ix, n) for n in pose["protected_pose_matrix_differences"])
    yaw = around([0, -789, 84.5], "z", entry["yaw"])
    pitch = around([0, -752, 116], "x", -entry["pitch"])
    transforms = {"pitch": yaw @ pitch, "yaw": yaw, "fixed": np.eye(4)}
    this_pose = {"index": ix, "yaw": entry["yaw"], "pitch": entry["pitch"], "actual_world_max_m": 0.0, "old_over_1e4": 0}
    for g, names in groups.items():
        t = transforms[g]
        for n in names:
            q, z = pose["objects"][n], neutral_b42[n]
            if q["parent"] != z["parent"]:
                parent_issues.append([ix, n])
            if q["local_vertices"] != z["local_vertices"] or q["triangles"] != z["triangles"]:
                geometry_issues.append([ix, n])
            local = z["local_vertices"]
            ideal_exported = apply(t, z["world_vertices"])
            ideal_neutral_matrix = apply(t @ np.asarray(z["evaluated_matrix"], dtype=np.float64), local)
            actual_matrix = apply(np.asarray(q["evaluated_matrix"], dtype=np.float64), local)
            actual_world = np.asarray(q["world_vertices"], dtype=np.float64)
            old_matrix = apply(np.asarray(old_poses[ix]["matrices"][n], dtype=np.float64), local)
            deltas = {"actual_world": actual_world - ideal_exported,
                      "matrix_world": actual_matrix - ideal_exported,
                      "pose_matrix_chain": actual_matrix - ideal_neutral_matrix,
                      "neutral_world_chain": ideal_neutral_matrix - ideal_exported,
                      "world_extraction": actual_world - actual_matrix,
                      "old_B38_matrix": old_matrix - ideal_exported}
            for k, delta in deltas.items():
                m = metric(delta)
                max_distance = max(summary[k]["distance_m"], m["distance_m"])
                if m["coordinate_m"] > summary[k]["coordinate_m"]:
                    summary[k].update({**m, "object": n, "yaw": entry["yaw"], "pitch": entry["pitch"]})
                summary[k]["distance_m"] = max_distance
                if m["coordinate_m"] > 1e-4:
                    summary[k]["over_1e4"] += 1
                    if k == "actual_world":
                        group_counts[g]["actual_world_over_1e4"] += 1
                    if k == "old_B38_matrix":
                        this_pose["old_over_1e4"] += 1
                        old_over_records.append([ix, n, m["coordinate_m"]])
            group_counts[g]["comparisons"] += 1
            this_pose["actual_world_max_m"] = max(this_pose["actual_world_max_m"], metric(deltas["actual_world"])["coordinate_m"])
            if q["matrix"] != q["evaluated_matrix"]:
                geometry_issues.append([ix, n, "object_vs_evaluated_matrix"])
    for n, g in [("B14.laser.platform", "fixed"), ("B14.laser.yaw", "yaw"), ("B14.laser.pitch", "pitch")]:
        q, z = pose["objects"][n], neutral_b42[n]
        expected = apply(transforms[g], [[z["evaluated_matrix"][j][3] for j in range(3)]])[0]
        err = float(np.max(np.abs(np.asarray(q["world_origin"]) - expected)))
        root_peak[n] = max(root_peak[n], err)
        if q["parent"] != z["parent"]:
            parent_issues.append([ix, n])
    for n, axis, degrees in [("B14.laser.yaw", 2, entry["yaw"]), ("B14.laser.pitch", 0, -entry["pitch"])]:
        channels = pose["root_channels"][n]
        angles = channels["rotation_euler"]
        if channels["rotation_mode"] != "XYZ" or abs(angles[axis] - math.radians(degrees)) > 1e-7 or any(abs(angles[j]) > 1e-9 for j in range(3) if j != axis):
            root_channel_issues.append([ix, n, "euler"])
        neutral_channel = neutral_channels[n]
        for key in ["location", "scale", "parent", "parent_inverse", "delta_location", "delta_scale", "rotation_mode"]:
            if channels[key] != neutral_channel[key]:
                root_channel_issues.append([ix, n, key])
    pose_summaries.append(this_pose)

restoration = read(B42 / "data/restoration.json")
result = read(B42 / "data/pose_result.json")
out = {"packet": {"files": 150, "inputs": 190, "paths_hashed": len(path_hashes), "differences": bad},
       "coverage": {"poses": len(pose_summaries), "mesh_comparisons": sum(x["comparisons"] for x in group_counts.values()),
                    "groups": group_counts, "root_comparisons": len(pose_summaries) * 3},
       "summary": summary, "root_origin_max_coordinate_m": root_peak,
       "pose_summaries": pose_summaries, "old_over_records": old_over_records,
       "parent_issues": parent_issues, "geometry_issues": geometry_issues,
       "root_channel_issues": root_channel_issues, "protected_author_flags": protected_author_flags,
       "neutral_full_snapshot_equal_to_B38": snapshot_old == snapshot_b42,
       "restoration_author_record": restoration,
       "candidate_sha256": digest(B38 / "workfiles/main_mount_correction2.blend"),
       "limitations": ["Pose files contain only 25 owned object matrices; 1913 protected pose matrices are absent, so C cannot independently recompute per-pose protected matrix equality.",
                       "Restoration record has booleans and changed-object names but no post-restoration full snapshot; C cannot independently compare the whole post snapshot.",
                       "117 discrete poses do not prove continuous kinematics, collision, contacts, source domains or visual effect."]}
(RUN / "data/independent_pose_results.json").write_text(json.dumps(out, indent=2))
assert not parent_issues and not geometry_issues and not root_channel_issues
assert not protected_author_flags
assert all(summary[k]["over_1e4"] == 0 for k in ["actual_world", "matrix_world"])
assert summary["old_B38_matrix"]["over_1e4"] == 100
assert all(x <= 1e-4 for x in root_peak.values())
assert len(pose_summaries) == 117 and sum(x["comparisons"] for x in group_counts.values()) == 2574
print(json.dumps({"packet": out["packet"], "coverage": out["coverage"], "summary": summary,
                  "root_origin_max_coordinate_m": root_peak,
                  "issues": {"parent": len(parent_issues), "geometry": len(geometry_issues), "root_channels": len(root_channel_issues), "author_protected_flags": len(protected_author_flags)},
                  "result_claim_passed": result["passed"]}, indent=2))
