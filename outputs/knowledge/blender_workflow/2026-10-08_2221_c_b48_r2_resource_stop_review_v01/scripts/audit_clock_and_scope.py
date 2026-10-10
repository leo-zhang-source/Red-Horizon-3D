#!/usr/bin/env python3
"""Static code-path and saved supervisor receipt review; no new clock probe."""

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
R2 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48/workfiles/registration_r2"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


reg = read(R2 / "data/registration_request.json")
env = read(R2 / "data/environment.json")
worker_clock = read(R2 / "data/worker_clock.json")
receipt = read(R2 / "data/worker_finalization.json")
supervisor = read(R2 / "data/supervisor_result.json")
finished = read(R2 / "data/supervisor_finished.json")
numeric = read(R2 / "data/numeric_result.json")
limits = reg["current_limits"]
assert "3.9.6" in env["python_version"] and "macOS" in env["platform"]
assert limits["worker_seconds"] == 1680 and limits["overall_seconds"] == 1800
assert limits["file_bytes"] == 268435456
assert worker_clock["worker_started_monotonic"] == receipt["worker_started_monotonic"]
assert receipt["gate"]["elapsed_after_primary_save"] == 18.414110625
assert supervisor["completion_gate"]["worker_observed_elapsed_seconds"] == 18.593763125
assert finished["post_result_save_elapsed_seconds"] == 18.85891675
assert supervisor["elapsed_after_final_saves_seconds"] == 18.859170583
assert supervisor["samples"] == 151 and supervisor["sampled_peak_tree_rss_bytes"] == 92946432
assert supervisor["stop"] is None and supervisor["exceptions"] == supervisor["termination_events"] == []
assert supervisor["worker_exit_code"] == 1 and numeric["status"] == "first_failure_stopped"
assert supervisor["status"] == "not_completed" and supervisor["completion_gate"]["complete"] is False
assert supervisor["completion_gate"]["reasons"] == ["worker_exit_not_zero", "worker_final_artifacts_invalid"]
assert supervisor["worker_validation"]["errors"] == ["worker_complete", "numeric_complete", "stages"]

supervisor_source = (R2 / "scripts/run_bounded.py").read_text()
worker_source = (R2 / "scripts/worker.py").read_text()
gate_source = (R2 / "scripts/completion_gates.py").read_text()
assert "launch=time.monotonic()" in supervisor_source
assert "'worker_started_monotonic':launch" in supervisor_source
assert "elapsed_worker=observed-launch" in supervisor_source
assert "E.started=clock['worker_started_monotonic']" in worker_source
assert "time.monotonic()-E.started" in worker_source
assert "receipt.get('finished_after_primary_save_monotonic',float('inf'))-launch" in gate_source
assert "worker_observed_completion_deadline" in gate_source

result = {
    "status": "resource_stop_with_cross_process_worker_clock_limitation",
    "registered_runtime": {"python_version": env["python_version"], "platform": env["platform"],
                           "executable": env["python_executable"]},
    "file_limit_bytes": limits["file_bytes"],
    "worker_limit_seconds": limits["worker_seconds"],
    "overall_limit_seconds": limits["overall_seconds"],
    "worker_receipt_cross_process_subtraction_seconds": receipt["gate"]["elapsed_after_primary_save"],
    "worker_receipt_accepted_as_independent_clock": False,
    "worker_launch_to_observed_exit_same_supervisor_clock_upper_seconds": supervisor["completion_gate"]["worker_observed_elapsed_seconds"],
    "supervisor_post_result_save_same_clock_seconds": finished["post_result_save_elapsed_seconds"],
    "supervisor_after_all_saves_same_clock_seconds": supervisor["elapsed_after_final_saves_seconds"],
    "sampled_supervisor_process_tree_peak_rss_bytes": supervisor["sampled_peak_tree_rss_bytes"],
    "rss_samples": supervisor["samples"],
    "sample_interval_seconds": supervisor["rss_poll_seconds"],
    "intersample_peak_unknown": True,
    "worker_exit_code": supervisor["worker_exit_code"],
    "supervisor_gate_reasons": supervisor["completion_gate"]["reasons"],
    "worker_artifact_gate_errors": supervisor["worker_validation"]["errors"],
    "worker_first_failure": numeric["first_failure"],
    "source_sha256": {"run_bounded.py": sha(R2 / "scripts/run_bounded.py"),
                      "worker.py": sha(R2 / "scripts/worker.py"),
                      "completion_gates.py": sha(R2 / "scripts/completion_gates.py")},
    "official_time_documentation": "https://docs.python.org/3/library/time.html#time.monotonic",
    "official_change_note": "The Python docs state that on macOS the clock became the same for all processes in Python 3.10; the registered runtime is 3.9.6.",
    "new_clock_probe": False,
    "interpretation": "The saved same-supervisor-process observation bounds this failed run well below its time limits. The worker/supervisor cross-process monotonic subtraction is not independently qualified as a success gate on this runtime. Capacity, not time/RSS, was the first recorded stop.",
}
(RUN / "data/clock_resource_audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"status": result["status"], "same_process_worker_upper": result["worker_launch_to_observed_exit_same_supervisor_clock_upper_seconds"],
                  "final_supervisor": result["supervisor_after_all_saves_same_clock_seconds"],
                  "sampled_peak_rss": result["sampled_supervisor_process_tree_peak_rss_bytes"]}, sort_keys=True))
