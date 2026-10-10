"""One registered, bounded C read-only Blender inspection; no retry."""
from pathlib import Path
import hashlib
import json
import os
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from blender_workflow_guard import command_hash, preflight

request = json.loads((RUN / "data/registration_supplement.json").read_text())
task_id = request["task_id"]
task = request["task"]
cmd = request["blender_argv"]
registered = json.loads((ROOT / "config/blender_workflow_control.json").read_text())["tasks"][task_id]
assert registered == task, "P registration differs from frozen request"
assert command_hash(request["argv"]) in task["commands_sha256"], "Outer command not registered"
assert preflight(ROOT, cmd, RUN / "logs/03_supplement_blender.log", task_id) is None, "Inner Blender guard rejected"
for entry in task["inputs"]:
    p = ROOT / entry["path"]
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
assert not (RUN / "data/supervisor_started.json").exists(), "No second execution"
(RUN / "data/supervisor_started.json").write_text(json.dumps({"time": time.time(), "task_id": task_id, "attempt": 1,
                                                                  "limit_seconds": 300, "limit_rss_bytes": 3 * 1024**3}))
start = time.monotonic()
log = RUN / "logs/03_supplement_blender.log"
peak = 0
samples = 0
reason = None
with log.open("x") as out:
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT,
                            start_new_session=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    while proc.poll() is None:
        try:
            ps = subprocess.run(["/bin/ps", "-axo", "pid=,pgid=,rss="], capture_output=True,
                                text=True, timeout=2, check=True)
            rss = 0
            for line in ps.stdout.splitlines():
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) != 3:
                    raise ValueError("Malformed ps row; RSS sample invalid")
                _pid, pgid, rss_kib = (int(v) for v in parts)
                if pgid == proc.pid:
                    rss += rss_kib * 1024
            if rss > 0:
                peak = max(peak, rss)
                samples += 1
            elif proc.poll() is None:
                reason = "live process-group RSS unavailable"
        except (ValueError, subprocess.SubprocessError):
            reason = "RSS supervision unavailable"
        if time.monotonic() - start > 300:
            reason = "300 second wall cap"
        if peak > 3 * 1024**3:
            reason = "3 GiB process-group RSS cap"
        if reason:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            break
        time.sleep(0.25)
    code = proc.wait()
print(log.read_text(), flush=True)
result_path = RUN / "data/supplement_result.json"
result = json.loads(result_path.read_text()) if result_path.is_file() else None
status = {"exit_code": code, "resource_stop": reason, "elapsed_seconds": time.monotonic() - start,
          "sampled_peak_rss_bytes": peak if samples else None, "rss_samples": samples,
          "result_written": result is not None, "passed": code == 0 and reason is None and result is not None and result["passed"],
          "retry": False}
(RUN / "data/supervisor_result.json").write_text(json.dumps(status, indent=2))
print(json.dumps(status), flush=True)
raise SystemExit(0 if status["passed"] else 1)
