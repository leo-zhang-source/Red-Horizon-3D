"""Freeze C read-only Blender supplement request; this script does not run Blender."""
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"
B38 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
sys.path.insert(0, str(ROOT / "tools"))
from blender_workflow_guard import command_hash

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def ref(path):
    return {"path": str(path.relative_to(ROOT)), "sha256": digest(path)}

assert not (RUN / "data/registration_supplement.json").exists()
packet_path = B42 / "data/fixed_handoff.json"
assert digest(packet_path) == "fbefda77e05e6c5eb3ca8d13dedcc5f19411355b9bc02044679bca51109537fa"
packet = json.loads(packet_path.read_text())
refs = {}
for item in packet["files"] + packet["inputs"]:
    p = ROOT / item["path"]
    assert digest(p) == item["sha256"], item["path"]
    refs[item["path"]] = item
for p in [packet_path,
          RUN / "reports/SPEC.md",
          RUN / "scripts/protection_supplement.py",
          RUN / "scripts/run_supervised.py",
          B38 / "scripts/scene_records.py",
          B38 / "workfiles/main_mount_correction2.blend",
          B42 / "data/pose_index.json",
          ROOT / "outputs/knowledge/blender_workflow/2026-10-08_1935_main_pose_validation_plan_v23/reports/C_READONLY_POSE_REVIEW_TASK.md"]:
    item = ref(p)
    refs[item["path"]] = item

base = json.loads((B42 / "data/registration_pose.json").read_text())
task = dict(base["task"])
task.update(operation="check", role="C", thread_id="01a119ef-aef0-74e0-8cdd-26096f530faa",
            writes_model=False, write_scope=None, task_evidence=ref(RUN / "reports/SPEC.md"),
            planning_assignment_id="P23_MAIN_POSE_VALIDATION",
            inputs=list(refs.values()), visual_acceptance=["Read-only independent protection/pose audit only; no visual or physical acceptance"])
runtime = "/Users/leozhang/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
blender = "/Applications/Blender.app/Contents/MacOS/Blender"
assert Path(runtime).is_file() and Path(blender).is_file()
outer = [runtime, str(RUN / "scripts/run_supervised.py")]
inner = [blender, "--background", "--factory-startup", str(B38 / "workfiles/main_mount_correction2.blend"),
         "--python-exit-code", "1", "--python", str(RUN / "scripts/protection_supplement.py")]
task["commands_sha256"] = [command_hash(outer), command_hash(inner)]
request = {"task_id": "C_P23_B42_PROTECTION_SUPPLEMENT", "task": task, "argv": outer, "blender_argv": inner,
           "candidate": ref(B38 / "workfiles/main_mount_correction2.blend"),
           "journal_log": str((RUN / "logs/04_registered_supervised_supplement.log").relative_to(ROOT)),
           "runtime_python_version": sys.version,
           "scope": "One C read-only independent extraction of 117 fixed B42 Euler poses; protected matrices/full restore. No model save, no geometry stage."}
with (RUN / "data/registration_supplement.json").open("x") as f:
    json.dump(request, f, indent=2)
print(json.dumps({"registration": ref(RUN / "data/registration_supplement.json"),
                  "inputs": len(task["inputs"]), "outer": outer, "inner": inner,
                  "python_version": sys.version}, indent=2))
