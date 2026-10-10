"""Small reusable P38 one-command launcher adapted from the existing V42 monitor.

The request and both argv arrays are P-registered. Own-process-group RSS is
sampled; unobserved peaks remain unknown. No worker starts after the deadline.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/scripts"))
from blender_workflow_guard import command_hash, preflight
from supervisor_support import parse_ps, stop_owned_group

parser = argparse.ArgumentParser()
parser.add_argument("--request", required=True)
args = parser.parse_args()
request_path = ROOT / args.request
request = json.loads(request_path.read_text())
task_id = request["task_id"]
control = json.loads((ROOT / "config/blender_workflow_control.json").read_text())
task = control["tasks"].get(task_id)
assert isinstance(task, dict) and task["thread_id"] == request["owner_thread_id"]
assert task["planning_assignment_id"] in control["planning_assignments"]
assert control["planning_assignments"][task["planning_assignment_id"]]["status"] == "released"
assert control["bounded_trial"]["active"] is True
assert task_id in control["bounded_trial"]["allowed_task_ids"]
assert request["hard_stop_at"] == control["bounded_trial"]["hard_stop_at"]
outer = [sys.executable, str(Path(__file__).resolve()), "--request", args.request]
registered_commands = set(task["commands_sha256"])
assert command_hash(request["outer_argv"]) in registered_commands
assert command_hash(request["worker_argv"]) in registered_commands
assert request["outer_argv"][-2:] == ["--request", args.request]
assert request["outer_argv"][1] == str(Path(__file__).resolve().relative_to(ROOT))
bound = {q["path"]: q["sha256"] for q in task["inputs"]}
for path in [args.request, str(Path(__file__).resolve().relative_to(ROOT))]:
    assert path in bound
for item in request["inputs"]:
    path = ROOT / item["path"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == item["sha256"] == bound[item["path"]], item["path"]
assert hashlib.sha256(request_path.read_bytes()).hexdigest() == bound[args.request]
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == bound[str(Path(__file__).resolve().relative_to(ROOT))]
worker = request["worker_argv"]
inner_log = ROOT / request["inner_log"]
reason = preflight(ROOT, worker, inner_log, task_id)
assert reason is None, reason
deadline = datetime.fromisoformat(request["hard_stop_at"])
remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
cap = int(request["max_seconds"])
assert 0 < cap <= 300 and remaining > cap + 3
rss_cap = int(request["rss_cap_bytes"])
assert 0 < rss_cap <= 3 * 1024 ** 3
marker = ROOT / request["started_marker"]
result_path = ROOT / request["result_path"]
assert not inner_log.exists() and not result_path.exists()
marker.parent.mkdir(parents=True, exist_ok=True)
with marker.open("x") as f:
    json.dump({"task_id": task_id, "request_sha256": hashlib.sha256(request_path.read_bytes()).hexdigest(),
               "worker_argv": worker, "started_utc": datetime.now(timezone.utc).isoformat(),
               "candidate_attempt": request.get("candidate_attempt")}, f)

started = time.monotonic()
peak = 0
samples = 0
stop_reason = None
proc = None
with inner_log.open("x") as log:
    proc = subprocess.Popen(worker, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    while proc.poll() is None:
        try:
            ps = subprocess.run(["/bin/ps", "-axo", "pid=,pgid=,rss="], capture_output=True, text=True,
                                timeout=2, check=True)
            rows = parse_ps(ps.stdout)
            group_rss = sum(rss * 1024 for _, pgid, rss in rows if pgid == proc.pid)
            if group_rss:
                peak = max(peak, group_rss)
                samples += 1
            elif proc.poll() is None:
                stop_reason = "live process group RSS unavailable"
        except (ValueError, subprocess.SubprocessError) as exc:
            stop_reason = "RSS supervision unavailable: " + repr(exc)
        if peak > rss_cap:
            stop_reason = "process group RSS cap"
        if time.monotonic() - started > cap:
            stop_reason = "per-command wall cap"
        if (deadline - datetime.now(timezone.utc)).total_seconds() < 3:
            stop_reason = "P38 hard stop approaching"
        if stop_reason:
            print("RESOURCE_STOP " + stop_reason, file=log, flush=True)
            stop_owned_group(proc)
            break
        time.sleep(0.25)
    code = proc.wait()
result = {"task_id": task_id, "worker_exit_code": code, "stop_reason": stop_reason,
          "seconds": time.monotonic() - started, "sampled_peak_group_rss_bytes": peak if samples else None,
          "rss_samples": samples, "rss_limit_bytes": rss_cap,
          "measurement_limit": "sampled process-group RSS; unobserved peaks cannot be certified",
          "inner_log": request["inner_log"], "candidate_attempt": request.get("candidate_attempt"),
          "success": code == 0 and stop_reason is None}
result_path.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result), flush=True)
raise SystemExit(0 if result["success"] else 1)
