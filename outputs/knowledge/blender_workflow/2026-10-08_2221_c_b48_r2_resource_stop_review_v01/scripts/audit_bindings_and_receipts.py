#!/usr/bin/env python3
"""Bounded read-only hash/receipt review; never imports or runs B's worker."""

import hashlib
import json
import resource
import sys
import time
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
B48 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48"
R2 = B48 / "workfiles/registration_r2"
start = time.monotonic()


def budget():
    if time.monotonic() - start >= 300:
        raise TimeoutError("C static file audit exceeded 300 seconds")
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != "darwin":
        peak *= 1024
    if peak >= 1024 ** 3:
        raise MemoryError("C static file audit exceeded 1 GiB")


def digest(path):
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            h.update(block)
            size += len(block)
            budget()
    return h.hexdigest(), size


def read(path):
    budget()
    return json.loads(path.read_text())


handoff_path = B48 / "data/final_handoff_r2.json"
handoff_sha, _ = digest(handoff_path)
assert handoff_sha == "e0e75555f270bfcde751a9c9f8066b88a0b4442b2d497c5586e7be1b6991103a"
handoff = read(handoff_path)
assert len(handoff["files"]) == 111 and len(handoff["inputs"]) == 315
for group in ("files", "inputs"):
    for row in handoff[group]:
        path = Path(row["path"]) if row.get("absolute") else ROOT / row["path"]
        actual_sha, actual_size = digest(path)
        assert actual_sha == row["sha256"], (group, row["path"], "hash")
        if "bytes" in row:
            assert actual_size == row["bytes"], (group, row["path"], "bytes")

reg_path = R2 / "data/registration_request.json"
reg_sha, _ = digest(reg_path)
assert reg_sha == "605884723e3f7ad99f191d8acd9b9bfc1f631c9810686f3e187ea39237da533f"
reg = read(reg_path)
categories = ("inputs", "scripts", "scope_records", "runtime_dependencies")
counts = {name: len(reg[name]) for name in categories}
assert counts == {"inputs": 263, "scripts": 20, "scope_records": 16, "runtime_dependencies": 81}
for group in categories:
    for row in reg[group]:
        path = Path(row["path"]) if row.get("absolute") else ROOT / row["path"]
        actual_sha, _ = digest(path)
        assert actual_sha == row["sha256"], (group, row["path"])

authorization = read(R2 / "data/p_execution_authorization.json")
marker = read(ROOT / reg["exclusive_marker"])
state = read(R2 / "data/state.json")
p_state_path = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2118_bridge_coherent_numeric_plan_v29/data/state.json"
p_state = read(p_state_path)
assert authorization["authorized"] is True and authorization["registration_sha256"] == reg_sha
assert marker["registration_sha256"] == reg_sha and marker["numeric_execution"] == 1 and marker["model_budget"] == 0
assert marker["authorization_sha256"] == digest(R2 / "data/p_execution_authorization.json")[0]
assert reg["argv"] == authorization["argv"] and reg["worker_argv"] == authorization["worker_argv"]
assert reg["requested_log"] == authorization["requested_log"]
assert reg["journal_timeout_seconds"] == authorization["journal_timeout_seconds"] == 1775
assert Path(reg["requested_log"]).is_absolute() is False
assert (ROOT / reg["requested_log"]).is_file()
assert state["P_execution_authorization"] == "not_issued"  # Stale state field; actual authorization/marker above are fixed evidence.
assert p_state["numeric_registered"] is True and p_state["numeric_used"] == 1 and p_state["numeric_remaining"] == 0
assert p_state["registration_sha256"] == reg_sha

numeric_path = R2 / "data/numeric_result.json"
worker_path = R2 / "data/worker_finalization.json"
supervisor_path = R2 / "data/supervisor_result.json"
finished_path = R2 / "data/supervisor_finished.json"
numeric, worker, supervisor, finished = map(read, (numeric_path, worker_path, supervisor_path, finished_path))
failure = read(R2 / "data/first_failure.json")
assert numeric["first_failure"] == failure == handoff["first_failure"]
assert supervisor["worker_validation"]["numeric_first_failure"] == failure
assert failure["category"] == "RESOURCE_STOP" and failure["code"] == "evidence_size_limit"
assert failure["phase"] == "bridge_parameter_arrangement"
assert failure["witness"] == {"table": "parameter_segment_pair_coverage", "file_bytes": 268434340, "total_bytes": 287446998}
assert worker["numeric_result_sha256"] == digest(numeric_path)[0]
assert finished["supervisor_result_sha256"] == digest(supervisor_path)[0]
assert worker["registration_sha256"] == finished["registration_sha256"] == reg_sha
assert supervisor["input_mismatches_before"] == supervisor["input_mismatches_after"] == []
assert supervisor["worker_exit_code"] == 1 and supervisor["status"] == "not_completed"
assert supervisor["completion_gate"]["complete"] is False and worker["gate"]["complete"] is False
assert numeric["numeric_executions"] == 1 and numeric["model_executions"] == 0
assert handoff["numeric_executions"] == handoff["R2_executions"] == 1 and handoff["R1_executions"] == 0
assert handoff["numeric_budget_remaining"] == 0 and handoff["model_executions"] == handoff["Blender_executions"] == 0
assert len(numeric["completed"]) == 1 and len(numeric["unperformed"]) == 28
assert numeric["completed"] == worker["completed"] == handoff["completed"]
assert numeric["unperformed"] == worker["unperformed"] == handoff["unperformed"]
assert set(numeric["completed"]) | set(numeric["unperformed"]) == set(reg["worker_required_stages"])
assert not (set(numeric["completed"]) & set(numeric["unperformed"]))

result = {
    "status": "fixed_packet_and_receipt_chains_match",
    "fixed_handoff_sha256": handoff_sha,
    "packet_counts": {"files": 111, "inputs": 315, "total": 426},
    "registration_sha256": reg_sha,
    "execution_binding_counts": {**counts, "total": sum(counts.values())},
    "execution_marker": reg["exclusive_marker"],
    "metadata_discrepancy": {"workfiles_state_P_execution_authorization": state["P_execution_authorization"],
                             "actual_authorization_file_authorized": authorization["authorized"],
                             "P29_current_state": {"path": str(p_state_path.relative_to(ROOT)), "sha256": digest(p_state_path)[0],
                                                   "numeric_registered": p_state["numeric_registered"], "numeric_used": p_state["numeric_used"],
                                                   "numeric_remaining": p_state["numeric_remaining"]},
                             "interpretation": "The historical workfiles state field was not advanced; fixed P authorization, marker, actual receipts, B48 final handoff and current P29 state agree that one authorized run used its 1/1 budget."},
    "worker_exit_code": supervisor["worker_exit_code"],
    "numeric_status": numeric["status"],
    "supervisor_status": supervisor["status"],
    "first_failure": failure,
    "completed": numeric["completed"],
    "unperformed": numeric["unperformed"],
    "numeric_to_worker_sha256": worker["numeric_result_sha256"],
    "supervisor_to_finished_sha256": finished["supervisor_result_sha256"],
    "current_binding_unchanged": True,
    "recorded_before_after_mismatches": [supervisor["input_mismatches_before"], supervisor["input_mismatches_after"]],
    "elapsed_seconds": time.monotonic() - start,
    "peak_C_audit_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
    "limit": "Read-only packet/receipt/hash audit; prior before/after state is based on immutable saved supervisor fields, not a reconstructed historic machine state.",
}
(RUN / "data/bindings_and_receipts.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
budget()
print(json.dumps({"status": result["status"], "packet": 426, "execution_bindings": 380,
                  "completed": 1, "unperformed": 28, "elapsed_seconds": result["elapsed_seconds"]}, sort_keys=True))
