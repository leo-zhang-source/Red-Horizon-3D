"""Activate the user-requested narrow P52 continuation, preserving P51 evidence."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib, json, shutil

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
B = Path(__file__).resolve().parents[1]
P = ROOT / 'outputs/knowledge/blender_workflow/2026-10-10_2255_resource_entry_plan_v52'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_text())
state = load(P / 'data/state.json')
assert state['status'] == 'ready_pending_root_T0'
assert sha(P / 'reports/TASK_CONTRACT.md') == state['contract_sha256']
inputs = load(P / 'data/inputs_v2.json')
assert sha(P / 'data/inputs_v2.json') == '4291d6a976215a7c3ccdc3267805f08b0588045e265aa3b77773614a2aa18b4d'
for item in inputs['inputs'].values():
    assert sha(ROOT / item['path']) == item['sha256'], item['path']
for name in ('backups', 'data/root', 'logs/root', 'reports'):
    (B / name).mkdir(parents=True, exist_ok=True)
protected = {}
for rel in ('tools/project_journal.py', 'tools/journal_runtime.py', 'tools/blender_workflow_guard.py', 'config/blender_workflow_control.json'):
    path = ROOT / rel; dest = B / 'backups' / path.name
    with dest.open('xb') as f: f.write(path.read_bytes())
    protected[rel] = {'sha256': sha(path), 'backup': str(dest.relative_to(ROOT))}
assert not (ROOT / 'tools/resource_runtime.py').exists()
base = ROOT / 'config/resource_runtime'
ledger = load(base / 'ledger.json')
assert ledger['backend_sha256'] == '4f5d796c33ed698920c0beef7acb2bdc1e33466a827856c6902d72fed150c28b'
assert ledger['operations'] == {} and all(v is None for v in ledger['slots'].values())
assert not list((base / 'denials').iterdir()) and not list((base / 'stopping').iterdir())
assert not any(p.is_symlink() for p in base.rglob('*'))
manifest = {str(p.relative_to(base)): sha(p) for p in base.rglob('*') if p.is_file()}
dest = B / 'backups/resource_runtime_before'
shutil.copytree(base, dest, copy_function=shutil.copy2)
assert manifest == {str(p.relative_to(dest)): sha(p) for p in dest.rglob('*') if p.is_file()}
control = load(ROOT / 'config/blender_workflow_control.json')
assert control['project_phase'] == 'user_paused' and control['user_pause']['active'] is True
assert len(control['tasks']) == 102 and not control['bounded_trial']['active']
now = datetime.now(timezone.utc)
activation = {
    'task': 'P52_INPUT_PERSISTENCE_AND_SYNC', 'T0': now.isoformat(),
    'contract_sha256': state['contract_sha256'], 'inputs_sha256': sha(P / 'data/inputs_v2.json'),
    'inputs_path': str((P / 'data/inputs_v2.json').relative_to(ROOT)),
    'pre_activation_failure': 'logs/root/01_activate.log: selected pre-T0 draft inputs.json; actual frozen contract uses inputs_v2.json. Failed before backup or production mutation.',
    'root': '01a1242b-5d4d-7003-8516-06c839552852',
    'preparation_start': state['preparation_start'],
    'pre_T0_preparation_wall_seconds': (now - datetime.fromisoformat(state['preparation_start'].replace('Z', '+00:00'))).total_seconds(),
    'initial_freeze_target': (now + timedelta(minutes=8)).isoformat(),
    'first_defect_collection_by': (now + timedelta(minutes=11)).isoformat(),
    'repair_latest_end': (now + timedelta(minutes=17)).isoformat(),
    'validation_end': (now + timedelta(minutes=20)).isoformat(),
    'hard_stop': (now + timedelta(minutes=25)).isoformat(),
    'prior_execution_seconds': 52.258801305, 'new_execution_cap_seconds': 30,
    'author_execution_cap_seconds': 4, 'review_execution_cap_seconds': 26,
    'group_caps_seconds': [7, 3, 6, 10], 'code_correction_cap': 1, 'tool_maintenance_cap': 1,
    'protected_baselines': protected, 'prior_canonical_manifest': manifest,
    'prior_canonical_ledger_sha256': sha(base / 'ledger.json'),
    'production_paused': True, 'models_allowed': False, 'hard_isolation': 'deferred_by_user'
}
authorization = {'source': 'current root conversation', 'latest_user_message': '继续',
    'prior_user_decision': '那就不完全限制进行下一步这个隔离先跳过。',
    'scope': 'P52 narrow resource-entry repair and tests; preserve production pause and existing evidence.',
    'thread_id': activation['root'], 'recorded_at': now.isoformat()}
for rel, value in [('data/root/activation.json', activation), ('data/root/user_authorization.json', authorization)]:
    with (B / rel).open('x') as f: json.dump(value, f, ensure_ascii=False, indent=2); f.write('\n')
print(json.dumps({k: activation[k] for k in ['T0', 'initial_freeze_target', 'repair_latest_end', 'validation_end', 'hard_stop', 'pre_T0_preparation_wall_seconds']}))
