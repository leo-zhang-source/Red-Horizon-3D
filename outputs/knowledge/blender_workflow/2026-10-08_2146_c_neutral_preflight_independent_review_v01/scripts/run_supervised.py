#!/usr/bin/python3
"""Single C worker, process-group time/RSS guard and before/after SHA binding."""

import argparse
import hashlib
import json
import os
import signal
import subprocess
import time
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def bindings(rows):
    records = []
    for row in rows:
        path = Path(row["path"])
        if not path.is_absolute():
            path = ROOT / path
        actual = sha(path) if path.is_file() else None
        records.append({"name": row["name"], "path": row["path"], "expected": row["sha256"],
                        "actual": actual, "same": actual == row["sha256"]})
    return records


def rss_for_group(pgid):
    scan = subprocess.run(["/bin/ps", "-axo", "pid=,pgid=,rss="], text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=5)
    total = 0
    for raw in scan.stdout.splitlines():
        columns = raw.split()
        if len(columns) != 3 or not all(x.isdecimal() for x in columns):
            raise RuntimeError(f"malformed ps row: {raw[:120]}")
        if int(columns[1]) == pgid:
            total += int(columns[2]) * 1024
    return total


def stop_group(process):
    if process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registration", required=True)
    args = parser.parse_args()
    reg_path = Path(args.registration).resolve()
    reg = json.loads(reg_path.read_text())
    if reg["mode"] != "one_actual_pure_json_independent_review":
        raise RuntimeError("mode mismatch")
    if reg["process_tree_seconds"] > 300 or reg["process_tree_bytes"] > 3 * 1024 ** 3:
        raise RuntimeError("resource limits exceed task")
    if reg["max_cells"] > 100000 or reg["max_narrow_pairs"] > 2000000:
        raise RuntimeError("geometry counters exceed task")
    rows = reg["inputs"] + reg["scripts"] + reg["runtime_inputs"]
    before = bindings(rows)
    if not all(x["same"] for x in before):
        raise RuntimeError("pre-run SHA binding failed")
    command = reg["worker_argv"]
    expected = [reg["runtime_inputs"][0]["path"],
                str(RUN / "scripts/worker_independent.py"), "--registration", str(reg_path)]
    if command != expected:
        raise RuntimeError("worker argv differs from frozen registration")
    started = time.monotonic()
    last_rss, peak_rss, samples, stop_reason = 0, 0, 0, None
    worker_log = RUN / "logs/03_independent_worker.log"
    process = None
    try:
        with worker_log.open("x") as log:
            process = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            while process.poll() is None:
                elapsed = time.monotonic() - started
                if elapsed > reg["process_tree_seconds"]:
                    stop_reason = "process_tree_timeout"
                    break
                last_rss = rss_for_group(process.pid)
                peak_rss = max(peak_rss, last_rss)
                samples += 1
                if last_rss > reg["process_tree_bytes"]:
                    stop_reason = "process_tree_memory"
                    break
                time.sleep(0.25)
        if stop_reason:
            stop_group(process)
        code = process.wait(timeout=5)
    except BaseException as exc:
        stop_reason = stop_reason or f"supervisor_exception:{exc!r}"
        if process is not None:
            stop_group(process)
        code = process.returncode if process is not None else None
    after = bindings(rows)
    integrity = {"before": before, "after": after}
    (RUN / "data/independent_input_integrity.json").write_text(json.dumps(integrity, indent=2) + "\n")
    result_path = RUN / "data/independent_result.json"
    result_status = json.loads(result_path.read_text()).get("status") if result_path.is_file() else None
    result = {"worker_exit_code": code, "stop_reason": stop_reason,
              "seconds": time.monotonic() - started, "peak_process_group_RSS_bytes": peak_rss,
              "RSS_samples": samples, "sample_interval_seconds": 0.25,
              "before_after_inputs_equal": all(x["same"] for x in before + after),
              "worker_result_status": result_status,
              "completed": code == 0 and stop_reason is None and result_status == "complete_independent_single_mesh_review"}
    (RUN / "data/independent_supervisor_result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True))
    if not result["completed"]:
        raise RuntimeError("C independent worker did not complete; preserve evidence")


if __name__ == "__main__":
    main()
