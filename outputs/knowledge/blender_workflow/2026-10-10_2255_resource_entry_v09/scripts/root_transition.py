"""Root-owned reversible install and control transitions; no model execution."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, importlib.util, json, os, subprocess, sys, time

START = time.monotonic()
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import journal_runtime as J
BASE = ROOT / 'config/resource_runtime'
CONTROL = ROOT / 'config/blender_workflow_control.json'
IDS = ('P52_probe_H', 'P52_probe_L1', 'P52_probe_L2')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_text())
activation = load(B / 'data/root/activation.json')
baseline_bytes = (B / 'backups/blender_workflow_control.json').read_bytes()
baseline = json.loads(baseline_bytes)
assert hashlib.sha256(baseline_bytes).hexdigest() == activation['protected_baselines']['config/blender_workflow_control.json']['sha256']
events = []

def protected(v):
    v = json.loads(json.dumps(v))
    v.pop('bounded_trial', None)
    for k in IDS:
        v['tasks'].pop(k, None)
    return v

def check_protected():
    value = load(CONTROL)
    assert protected(value) == protected(baseline), 'unrelated control writer: preserve current bytes'
    assert value['project_phase'] == 'user_paused' and value['user_pause']['active'] is True
    for rel in ('tools/journal_runtime.py', 'tools/blender_workflow_guard.py'):
        assert sha(ROOT / rel) == activation['protected_baselines'][rel]['sha256'], rel

def atomic_bytes(path, raw):
    temp = path.with_name(path.name + '.p52-root-tmp')
    with temp.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    os.replace(temp, path)

def control_bytes(raw):
    assert protected(json.loads(raw)) == protected(baseline)
    with J.transaction(BASE):
        check_protected()
        atomic_bytes(CONTROL, raw)

def node(name):
    check_protected()
    e = {'node': name, 'utc': datetime.now(timezone.utc).isoformat(),
         'elapsed_s': time.monotonic() - START,
         'control_sha256': sha(CONTROL),
         'journal_sha256': sha(ROOT / 'tools/project_journal.py'),
         'backend_sha256': sha(ROOT / 'tools/resource_runtime.py') if (ROOT / 'tools/resource_runtime.py').exists() else None,
         'ledger_sha256': sha(BASE / 'ledger.json') if (BASE / 'ledger.json').exists() else None}
    events.append(e)
    return e

def sources(freeze):
    f = load(freeze)
    for name in ('project_journal.py', 'resource_runtime.py'):
        assert sha(B / 'scripts/candidate' / name) == f['source_hashes'][name], name
    if 'probe_registration_sha256' in f:
        assert sha(B / 'data/author/probe_registration.json') == f['probe_registration_sha256']
    return f

def copy_candidate(freeze):
    f = sources(freeze)
    for name in ('resource_runtime.py', 'project_journal.py'):
        atomic_bytes(ROOT / 'tools' / name, (B / 'scripts/candidate' / name).read_bytes())
        assert sha(ROOT / 'tools' / name) == f['source_hashes'][name]

def checker(spec, phase, freeze, name):
    dest = B / 'data/review' / (name + '.json')
    run = subprocess.run([sys.executable, '-B', spec['checker'], '--phase', phase,
                          '--control-sha', sha(CONTROL), '--freeze', str(freeze), '--out', str(dest)],
                         cwd=ROOT, capture_output=True, text=True, timeout=1)
    events.append({'checker': name, 'returncode': run.returncode, 'result': str(dest),
                   'stdout': run.stdout, 'stderr': run.stderr})
    assert run.returncode == 0, run.stdout + run.stderr

def historical_unchanged():
    for rel,digest in activation['prior_canonical_manifest'].items():
        if rel != 'ledger.json': assert sha(BASE / rel) == digest, rel

def clean_ledger():
    v = load(BASE / 'ledger.json')
    assert not v['operations'] and all(x is None for x in v['slots'].values()), 'active canonical work'
    assert not list((BASE / 'denials').iterdir()) and not list((BASE / 'stopping').iterdir()), 'unresolved canonical denial'
    historical_unchanged()
    return v

def migrate_binding(expected, target):
    with J.transaction(BASE):
        v = clean_ledger()
        assert v['backend_sha256'] == expected
        before = sha(BASE / 'ledger.json')
        v['backend_sha256'] = target
        J.atomic(BASE / 'ledger.json', v)
        events.append({'node': 'canonical_binding_migration', 'from': expected, 'to': target,
                       'before_sha256': before, 'after_sha256': sha(BASE / 'ledger.json'),
                       'old_operation_files_preserved': True})

def install(freeze):
    assert sha(CONTROL) == activation['protected_baselines']['config/blender_workflow_control.json']['sha256']
    assert sha(ROOT / 'tools/project_journal.py') == activation['protected_baselines']['tools/project_journal.py']['sha256']
    assert BASE.is_dir() and not (ROOT / 'tools/resource_runtime.py').exists()
    for rel,digest in activation['prior_canonical_manifest'].items():
        assert sha(BASE / rel) == digest, rel
    clean_ledger()
    check_protected(); sources(freeze)
    reg = load(B / 'data/author/probe_registration.json')
    assert set(reg['tasks']) == set(IDS) and reg['trial']['allowed_task_ids'] == list(IDS)
    assert reg['trial']['id'] == 'P52_RESOURCE_ENTRY_TRIAL'
    assert datetime.fromisoformat(reg['trial']['hard_stop_at']) <= datetime.fromisoformat(activation['validation_end'])
    for task in reg['tasks'].values():
        assert task['operation'] == 'runtime_probe' and task['writes_model'] is False
    copy_candidate(freeze)
    migrate_binding(load(B / 'backups/resource_runtime_before/ledger.json')['backend_sha256'], sources(freeze)['source_hashes']['resource_runtime.py'])
    value = json.loads(baseline_bytes); value['bounded_trial'] = reg['trial']; value['tasks'].update(reg['tasks'])
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    assert len(raw) <= 4194304
    control_bytes(raw)
    with (B / 'data/root/installed_probe_control.json').open('xb') as f:
        f.write(raw)
    node('initial_installed')

def rollback_exercise(spec_path, freeze):
    spec = load(spec_path); sources(freeze); check_protected()
    before = CONTROL.read_bytes()
    assert set(IDS).issubset(load(CONTROL)['tasks'])
    assert not load(BASE / 'ledger.json')['operations'], 'rollback requires no active work'
    assert not list((BASE / 'denials').iterdir()) and not list((BASE / 'stopping').iterdir())
    ledger_sha = sha(BASE / 'ledger.json')
    candidate_code = sources(freeze)['source_hashes']['resource_runtime.py']
    baseline_code = load(B / 'backups/resource_runtime_before/ledger.json')['backend_sha256']
    parked = B / 'backups/resource_runtime.rollback_exercise.py'
    assert not parked.exists()
    try:
        control_bytes(baseline_bytes)
        atomic_bytes(ROOT / 'tools/project_journal.py', (B / 'backups/project_journal.py').read_bytes())
        os.replace(ROOT / 'tools/resource_runtime.py', parked)
        migrate_binding(candidate_code, baseline_code)
        node('baseline_restored'); checker(spec, 'baseline', freeze, 'rollback_baseline_check')
        for item in spec['checks']:
            t = time.monotonic()
            run = subprocess.run(item['argv'], cwd=ROOT, capture_output=True, text=True, timeout=1.5)
            log = Path(item['log_path'])
            rec = {'id': item['id'], 'argv': item['argv'], 'returncode': run.returncode,
                   'elapsed_s': time.monotonic() - t, 'stdout': run.stdout, 'stderr': run.stderr,
                   'log_path': str(log), 'log_sha256': sha(log) if log.exists() else None}
            events.append(rec)
            assert run.returncode == item['expected_exit'], rec
            if item.get('log_contains'):
                assert log.exists() and item['log_contains'] in log.read_text(), rec
            elif not log.exists():
                assert item['id'] in spec['missing_log_allowed_for_parser_rejection']
        node('baseline_checks')
    finally:
        copy_candidate(freeze)
        migrate_binding(baseline_code, candidate_code)
        node('candidate_restored')
        control_bytes(before)
        node('probe_control_reinstated')
    checker(spec, 'candidate', freeze, 'rollback_candidate_check')
    assert load(BASE / 'ledger.json')['backend_sha256'] == candidate_code
    historical_unchanged()
    assert CONTROL.read_bytes() == before
    assert time.monotonic() - START < 6, 'group3 cap exceeded'

def stale_binding_exercise(freeze):
    sources(freeze); check_protected()
    ledger = BASE / 'ledger.json'
    before = ledger.read_bytes(); original = json.loads(before)
    assert not original['operations'], 'no workload may be active'
    denials = {str(p): sha(p) for p in (BASE / 'denials').iterdir()}
    assert denials, 'run only after deliberate Unknown family'
    damaged = dict(original); damaged['backend_sha256'] = '0' * 64
    bad_bytes = (json.dumps(damaged, indent=2) + '\n').encode()
    store = B / 'data/root/stale_binding_journal'
    log = B / 'logs/review/g6_root_stale_binding_worker.log'
    reg = load(B / 'data/author/probe_registration.json')
    try:
        with J.transaction(BASE):
            assert ledger.read_bytes() == before
            atomic_bytes(ledger, bad_bytes)
        command = [sys.executable, '-B', str(ROOT / 'tools/project_journal.py'),
                   '--store', str(store), 'run', '--log', str(log), '--timeout', '1',
                   '--managed-task', 'P52_probe_H', '--', *reg['commands']['P52_probe_H']]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1)
        records = [load(p) for p in (store / 'operations').glob('*.json')]
        events.append({'node': 'stale_binding_cli', 'command': command, 'returncode': run.returncode,
                       'stdout': run.stdout, 'stderr': run.stderr, 'receipts': records})
        assert run.returncode == 125 and len(records) == 1
        assert records[0]['pid'] is None and records[0]['confirmed'] is False
        assert 'invalid canonical ledger' in records[0]['reason'], 'do not count preexisting denial as this test'
    finally:
        with J.transaction(BASE):
            assert ledger.read_bytes() == bad_bytes, 'preserve unexpected concurrent ledger change'
            atomic_bytes(ledger, before)
    assert ledger.read_bytes() == before
    assert all(sha(Path(p)) == digest for p, digest in denials.items())
    assert len(list((BASE / 'denials').iterdir())) > len(denials)
    node('stale_binding_restored_original_unknown_preserved')
    assert time.monotonic() - START < 2, 'root group6 share exceeded'

p = argparse.ArgumentParser()
p.add_argument('action', choices=['install', 'rollback_exercise', 'stale_binding_exercise', 'restore_control', 'rollback_final'])
p.add_argument('--freeze', type=Path, default=B / 'data/author/freeze_initial.json')
p.add_argument('--spec', type=Path, default=B / 'data/review/rollback_spec.json')
p.add_argument('--receipt', type=Path, required=True)
a = p.parse_args()
failure = None
try:
    assert not a.receipt.exists(), 'unique root receipt required'
    if a.action == 'install': install(a.freeze)
    elif a.action == 'rollback_exercise': rollback_exercise(a.spec, a.freeze)
    elif a.action == 'stale_binding_exercise': stale_binding_exercise(a.freeze)
    elif a.action == 'restore_control':
        control_bytes(baseline_bytes); node('baseline_control_restored')
    else:
        assert all(r['status'] == 'stop_unconfirmed' for r in load(BASE / 'ledger.json')['operations'].values()), 'confirmed active work must stop before restoration'
        assert sha(B / 'backups/project_journal.py') == activation['protected_baselines']['tools/project_journal.py']['sha256']
        control_bytes(baseline_bytes)
        atomic_bytes(ROOT / 'tools/project_journal.py', (B / 'backups/project_journal.py').read_bytes())
        backend = ROOT / 'tools/resource_runtime.py'
        parked = B / 'backups/resource_runtime.final_rollback.py'
        if backend.exists():
            assert not parked.exists(), 'preserve prior rollback copy'
            os.replace(backend, parked)
        if not load(BASE / 'ledger.json')['operations'] and not list((BASE / 'denials').iterdir()) and not list((BASE / 'stopping').iterdir()):
            migrate_binding(load(BASE / 'ledger.json')['backend_sha256'], load(B / 'backups/resource_runtime_before/ledger.json')['backend_sha256'])
        event = node('final_baseline_restored_canonical_evidence_preserved')
        assert event['journal_sha256'] == activation['protected_baselines']['tools/project_journal.py']['sha256']
        assert event['control_sha256'] == activation['protected_baselines']['config/blender_workflow_control.json']['sha256']
        assert event['backend_sha256'] is None
except BaseException as exc:
    failure = repr(exc)
finally:
    result = {'action': a.action, 'passed': failure is None, 'failure': failure,
              'events': events, 'elapsed_s': time.monotonic() - START,
              'lock_metrics': list(J.LOCK_METRICS), 'models_started': False,
              'freeze_path': str(a.freeze), 'freeze_sha256': sha(a.freeze) if a.freeze.exists() else None,
              'registration_sha256': sha(B / 'data/author/probe_registration.json'),
              'activation_sha256': sha(B / 'data/root/activation.json')}
    with a.receipt.open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=2); f.write('\n')
    print(json.dumps(result, ensure_ascii=False))
if failure: raise SystemExit(1)
