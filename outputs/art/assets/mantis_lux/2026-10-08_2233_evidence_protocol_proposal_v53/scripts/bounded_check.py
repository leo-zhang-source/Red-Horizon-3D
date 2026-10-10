"""Only B53 static/synthetic scripts; no production runner. Same-process clock."""
from pathlib import Path
import os, sys, time, json, subprocess, signal, hashlib

B = Path(__file__).resolve().parents[1]
ROOT = next(p for p in B.parents if (p / 'AGENTS.md').is_file())

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''): h.update(part)
    return h.hexdigest()

def main():
    start = time.monotonic()
    name, script = sys.argv[1:3]
    target = (B / 'scripts' / script).resolve()
    assert target.parent == (B / 'scripts').resolve()
    assert script in {'static_audit.py', 'synthetic_controls.py', 'prepare_handoff.py', 'freeze_handoff.py', 'verify_handoff.py'}
    out = B / 'logs' / (name + '_child.log')
    receipt = B / 'data' / (name + '_resource.json')
    assert not receipt.exists()
    samples, peak, stop, events = 0, 0, None, []
    def rss():
        p = subprocess.run(['/bin/ps', '-axo', 'pid=,ppid=,rss='], capture_output=True,
                           text=True, check=True, timeout=2)
        rows = [tuple(map(int, s.split())) for s in p.stdout.splitlines()]
        ids = {os.getpid()}
        while True:
            more = {pid for pid, parent, size in rows if parent in ids}
            if more <= ids: break
            ids |= more
        assert any(pid == os.getpid() for pid, parent, size in rows)
        return sum(size * 1024 for pid, parent, size in rows if pid in ids)
    with out.open('xb') as f:
        child = subprocess.Popen([sys.executable, '-B', str(target)], cwd=ROOT,
                                 stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while child.poll() is None:
                value = rss(); peak = max(peak, value); samples += 1
                if value >= 1024**3: stop = 'RSS_limit'; break
                if time.monotonic() - start >= 285: stop = 'early_deadline'; break
                time.sleep(.05)
        except BaseException as exc: stop = 'monitor_exception:' + repr(exc)
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM); events.append('TERM')
                try: child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL); events.append('KILL'); child.wait(timeout=2)
        code = child.returncode
    elapsed = time.monotonic() - start
    fixture_bytes = sum(p.stat().st_size for p in (B / 'data' / 'synthetic').rglob('*') if p.is_file()) if (B / 'data' / 'synthetic').exists() else 0
    result = dict(script=str(target.relative_to(ROOT)), script_sha256=digest(target),
                  runtime=sys.executable, runtime_sha256=digest(Path(sys.executable)),
                  python=sys.version, elapsed_through_child_log_close_seconds=elapsed,
                  sampled_peak_tree_rss_bytes=peak, samples=samples, sampling_seconds=.05,
                  transient_peaks_unknown=True, stop=stop, exit_code=code,
                  termination_events=events, synthetic_artifact_bytes=fixture_bytes,
                  production_geometry_executions=0, model=0, Blender=0, render=0)
    receipt.write_text(json.dumps(result, indent=2) + '\n')
    final = time.monotonic() - start
    print(json.dumps(dict(result, elapsed_after_receipt_save_seconds=final)))
    return 0 if code == 0 and stop is None and final < 300 and fixture_bytes <= 64 * 1024**2 else 1

if __name__ == '__main__': sys.exit(main())
