#!/usr/bin/env python3
"""Static SHA audit and exact one-run C registration; no geometry execution."""

import hashlib
import json
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B49 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2122_main_neutral_preflight_v49"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def item(name, path):
    path = Path(path)
    return {"name": name, "path": str(path if path.is_absolute() else path.relative_to(ROOT)),
            "sha256": sha(path)}


handoff_path = B49 / "data/fixed_handoff.json"
handoff = json.loads(handoff_path.read_text())
if sha(handoff_path) != "6262cd61f724f3b7c9c7052761a5922561b7849573aa957d53e70894e2bcd399":
    raise RuntimeError("B49 handoff changed")
mismatches = []
for group in ("files", "inputs", "runtime_inputs"):
    for ref in handoff[group]:
        path = Path(ref["path"])
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() or sha(path) != ref["sha256"]:
            mismatches.append({"group": group, "path": ref["path"]})
audit = {"handoff_sha256": sha(handoff_path),
         "counts": {group: len(handoff[group]) for group in ("files", "inputs", "runtime_inputs")},
         "mismatches": mismatches}
(RUN / "data/B49_packet_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
if mismatches:
    raise RuntimeError("B49 fixed reference mismatch")

input_paths = {
    "B38_actual_geometry": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json",
    "B31_full_actual_geometry": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json",
    "B38_scene_manifest": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json",
    "B38_internal_joint_scope": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/internal_joint_scope.json",
    "B47_G0_reference_map": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/G0_reference_map.json",
    "B38_candidate_blend_readonly": ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/workfiles/main_mount_correction2.blend",
    "B49_fixed_handoff": handoff_path,
    "B49_neutral_result_claim": B49 / "data/neutral_result.json",
}
script_paths = {name: RUN / "scripts" / name for name in
                ("geom_core.py", "worker_independent_r2.py", "run_supervised_r2.py",
                 "synthetic_controls.py", "synthetic_supervisor_r2.py")}
runtime = Path("/usr/bin/python3")
reg_path = RUN / "data/registration_request_r2.json"
registration = {
    "revision": "R2",
    "mode": "one_actual_pure_json_independent_review",
    "task": "C_P30_B49_NEUTRAL_PREFLIGHT_INDEPENDENT_REVIEW",
    "fixed_B49_handoff_sha256": audit["handoff_sha256"],
    "scope": "26 frozen meshes, four ordered coordinate references; no B49 geometry kernel import",
    "method": "exact binary64 coordinates scaled to common power-of-two integers; closed oriented edge/link/volume topology; all within-mesh i<j pairs with strict AABB early reject and exact segment-triangle clipping",
    "inputs": [item(name, path) for name, path in input_paths.items()],
    "scripts": [item(name, path) for name, path in script_paths.items()],
    "runtime_inputs": [item("system_python3", runtime)],
    "worker_argv": [str(runtime), str(RUN / "scripts/worker_independent_r2.py"),
                    "--registration", str(reg_path)],
    "supervisor_argv": [str(runtime), str(RUN / "scripts/run_supervised_r2.py"),
                        "--registration", str(reg_path)],
    "journal_log": str((RUN / "logs/08_actual_independent_supervisor_r2.log").relative_to(ROOT)),
    "process_tree_seconds": 300,
    "process_tree_bytes": 3 * 1024 ** 3,
    "worker_seconds": 270,
    "max_cells": 100000,
    "max_narrow_pairs": 2000000,
    "cell_count_definition": "retained input triangles; exact predicates do not construct arrangement cells",
    "first_failure_stop": True,
    "automatic_retry": False,
    "actual_geometry_runs_so_far": 0,
    "expected_outputs": ["data/independent_result.json", "data/independent_input_integrity_r2.json",
                         "data/independent_supervisor_result_r2.json", "logs/09_independent_worker_r2.log"],
}
reg_path.write_text(json.dumps(registration, indent=2) + "\n")
print(json.dumps({"handoff_counts": audit["counts"], "mismatches": mismatches,
                  "registration_path": str(reg_path), "registration_sha256": sha(reg_path),
                  "supervisor_argv": registration["supervisor_argv"]}))
