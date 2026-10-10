"""Read-only post-run audit of C's captured protected matrices and full snapshots."""
from pathlib import Path
import hashlib
import json
import struct

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"

def read(path):
    return json.loads(path.read_text())

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

rows = read(RUN / "data/protected_pose_digests.json")
neutral = read(RUN / "data/neutral_protected_matrices.json")
ids = rows["protected_ids"]
assert len(ids) == 1913 and ids == sorted(ids) and set(ids) == set(neutral)
h = hashlib.sha256()
for n in ids:
    name = n.encode("utf-8")
    values = neutral[n]
    assert len(values) == 16
    h.update(struct.pack("<I", len(name)))
    h.update(name)
    h.update(struct.pack("<16d", *values))
baseline = h.hexdigest()
assert baseline == rows["neutral_sha256"]
assert len(rows["poses"]) == 117
assert all(p["index"] == i for i, p in enumerate(rows["poses"]))
assert all(p["protected_matrix_sha256"] == baseline and p["same_protected_digest_as_neutral"] and
           p["protected_difference_count"] == 0 and not p["protected_difference_ids"] and
           not p["owned_matrix_difference_ids"] and not p["owned_geometry_difference_ids"]
           for p in rows["poses"])
pre = read(RUN / "data/neutral_full_snapshot.json")
post = read(RUN / "data/restored_full_snapshot.json")
frozen = read(B38 / "data/reopened_snapshot_r3.json")
assert pre == frozen and post == pre and len(pre["objects"]) == 1938
restoration = read(RUN / "data/independent_restoration.json")
assert restoration["neutral_snapshot_sha256"] == digest(RUN / "data/neutral_full_snapshot.json")
assert restoration["restored_snapshot_sha256"] == digest(RUN / "data/restored_full_snapshot.json")
assert restoration["snapshot_equal"] and restoration["root_euler_restored"] and not restoration["changed_objects"]
assert restoration["candidate_sha256_after"] == digest(B38 / "workfiles/main_mount_correction2.blend")
assert restoration["candidate_sha256_after"] == "fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a"
supervisor = read(RUN / "data/supervisor_result.json")
result = read(RUN / "data/supplement_result.json")
assert supervisor["passed"] and supervisor["exit_code"] == 0 and supervisor["resource_stop"] is None and not supervisor["retry"]
assert result["passed"] and result["completed_poses"] == 117 and not result["errors"]
out = {"protected_count": len(ids), "pose_count": len(rows["poses"]), "all_pose_digests_equal_neutral": True,
       "baseline_protected_sha256": baseline, "full_scene_objects": len(pre["objects"]),
       "pre_equals_B38_R3": pre == frozen, "post_equals_pre": post == pre,
       "neutral_snapshot_sha256": restoration["neutral_snapshot_sha256"],
       "restored_snapshot_sha256": restoration["restored_snapshot_sha256"],
       "candidate_sha256": restoration["candidate_sha256_after"],
       "blender_exit_code": supervisor["exit_code"], "supervisor_seconds": supervisor["elapsed_seconds"],
       "sampled_peak_rss_bytes": supervisor["sampled_peak_rss_bytes"],
       "limits": "Same 117 discrete temporary poses only; no continuous geometry, collision or visual proof"}
(RUN / "data/independent_supplement_audit.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
