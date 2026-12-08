"""Independent read-only checks at root-owned installation/rollback nodes."""
from pathlib import Path
import argparse, datetime, hashlib, json, sys, time

started = time.monotonic()
B = Path(__file__).resolve().parents[2]
ROOT = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
p = argparse.ArgumentParser()
p.add_argument('--phase', choices=['baseline', 'candidate'], required=True)
p.add_argument('--control-sha', required=True)
p.add_argument('--freeze', type=Path)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
sha = lambda x: hashlib.sha256(x.read_bytes()).hexdigest()
load = lambda x: json.loads(x.read_text())
activation = load(B / 'data/root/activation.json')
baseline = load(B / 'backups/blender_workflow_control.json')
control_path = ROOT / 'config/blender_workflow_control.json'
current = load(control_path)
failures = []
def ck(name, yes):
    if not yes:
        failures.append(name)
def protected(value):
    x = json.loads(json.dumps(value))
    x.pop('bounded_trial', None)
    for key in ['P52_probe_H', 'P52_probe_L1', 'P52_probe_L2']:
        x['tasks'].pop(key, None)
    return x
ck('protected old fields/tasks equal baseline', protected(current) == protected(baseline))
ck('real production pause retained', current['project_phase'] == 'user_paused' and current['user_pause']['active'] is True)
ck('exact expected control bytes', sha(control_path) == a.control_sha)
hashes = {name: sha(ROOT / name) for name in ['tools/project_journal.py', 'tools/journal_runtime.py', 'tools/blender_workflow_guard.py']}
for name in ['tools/journal_runtime.py', 'tools/blender_workflow_guard.py']:
    ck('unchanged ' + name, hashes[name] == activation['protected_baselines'][name]['sha256'])
if a.phase == 'baseline':
    ck('baseline journal exact bytes', hashes['tools/project_journal.py'] == activation['protected_baselines']['tools/project_journal.py']['sha256'])
    ck('baseline control exact bytes', sha(control_path) == activation['protected_baselines']['config/blender_workflow_control.json']['sha256'])
    ck('no probe registrations in baseline', not any(k in current['tasks'] for k in ['P52_probe_H','P52_probe_L1','P52_probe_L2']))
else:
    frozen = load(a.freeze)['source_hashes']
    ck('candidate journal exact bytes', hashes['tools/project_journal.py'] == frozen['project_journal.py'])
    backend = ROOT / 'tools/resource_runtime.py'
    hashes['tools/resource_runtime.py'] = sha(backend)
    ck('candidate backend exact bytes', hashes['tools/resource_runtime.py'] == frozen['resource_runtime.py'])
ledger_path=ROOT/'config/resource_runtime/ledger.json'
ledger=load(ledger_path)
ck('empty canonical slots and operations', not ledger['operations'] and all(v is None for v in ledger['slots'].values()))
ck('canonical source binding',ledger['backend_sha256']==(load(B/'backups/resource_runtime_before/ledger.json')['backend_sha256'] if a.phase=='baseline' else frozen['resource_runtime.py']))
for rel,digest in activation['prior_canonical_manifest'].items():
    if rel not in ('ledger.json','journal.lock'):ck('old canonical receipt retained '+rel,sha(ROOT/'config/resource_runtime'/rel)==digest)
out = {'phase': a.phase, 'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'passed': not failures, 'failures': failures, 'actual_hashes': hashes, 'control_sha256': sha(control_path), 'control_bytes': control_path.stat().st_size, 'old_task_count': len(baseline['tasks']), 'protected_fields_equal': protected(current) == protected(baseline), 'elapsed_s': time.monotonic() - started}
a.out.write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps({'phase':a.phase,'passed':out['passed'],'failures':failures,'elapsed_s':out['elapsed_s']}))
raise SystemExit(0 if not failures else 1)
