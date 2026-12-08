"""Freeze installation baselines and start the bounded P51 implementation window."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
B = Path(__file__).resolve().parents[1]
P = ROOT / 'outputs/knowledge/blender_workflow/2026-10-10_1520_resource_entry_plan_v51'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
s = json.loads((P / 'data/state.json').read_text())
assert s.get('contract_sha256') == sha(P / 'reports/TASK_CONTRACT.md')
review = ROOT / 'outputs/knowledge/blender_workflow/2026-10-10_1502_resource_validation_v07/data/review/FINAL_REVIEW_RECEIPT.json'
assert sha(review) == '4cb7734a0ceea490004f87b52fa7bdc25ff36ed86426c198ad158f1e0bd7ef53'
assert not (ROOT / 'tools/resource_runtime.py').exists()
assert not (ROOT / 'config/resource_runtime').exists()
for name in ('backups', 'data/root', 'logs/root', 'reports'):
    (B / name).mkdir(parents=True, exist_ok=True)
protected = {}
for rel in ['tools/project_journal.py', 'tools/journal_runtime.py', 'tools/blender_workflow_guard.py',
            'config/blender_workflow_control.json']:
    original = ROOT / rel
    backup = B / 'backups' / original.name
    with backup.open('xb') as f:
        f.write(original.read_bytes())
    assert sha(backup) == sha(original)
    protected[rel] = {'sha256': sha(original), 'backup': str(backup.relative_to(ROOT))}
control = json.loads((ROOT / 'config/blender_workflow_control.json').read_text())
assert control['project_phase'] == 'user_paused' and control['user_pause']['active'] is True
assert len(control['tasks']) == 102 and control['bounded_trial']['active'] is False
now = datetime.now(timezone.utc)
activation = {
    'task': 'P51_REAL_JOURNAL_ENTRY_INTEGRATION', 'T0': now.isoformat(),
    'contract_sha256': s['contract_sha256'], 'root': '01a1242b-5d4d-7003-8516-06c839552852',
    'preparation_start': '2026-10-10T22:20:16Z',
    'pre_T0_preparation_wall_seconds': (now - datetime(2026, 10, 10, 22, 20, 16, tzinfo=timezone.utc)).total_seconds(),
    'initial_freeze_target': (now + timedelta(minutes=9)).isoformat(),
    'first_independent_review_by': (now + timedelta(minutes=12)).isoformat(),
    'correction_latest_end': (now + timedelta(minutes=15)).isoformat(),
    'validation_end': (now + timedelta(minutes=20)).isoformat(),
    'hard_stop': (now + timedelta(minutes=25)).isoformat(),
    'prior_execution_seconds': 46.508891223, 'new_execution_cap_seconds': 40,
    'author_execution_cap_seconds': 5, 'review_execution_cap_seconds': 35,
    'protected_baselines': protected, 'control_tasks': 102,
    'production_paused': True, 'models_allowed': False,
    'writer': 'root installs; reviewer controls only registered probe fields during test lease',
    'hard_isolation': 'deferred_by_user'
}
with (B / 'data/root/activation.json').open('x') as f:
    json.dump(activation, f, ensure_ascii=False, indent=2); f.write('\n')
with (B / 'data/root/user_authorization.json').open('x') as f:
    json.dump({'source': 'current root conversation user messages',
               'initial_scope': '按照这个计划去优化。',
               'latest_scope': '那就不完全限制进行下一步这个隔离先跳过。',
               'interpretation': 'Continue the authorized optimization and resource repair; defer full hard isolation. This bounded technical integration does not start modeling.',
               'thread_id': activation['root'], 'recorded_at': now.isoformat()}, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({k: activation[k] for k in ['T0', 'initial_freeze_target', 'correction_latest_end', 'validation_end', 'hard_stop', 'pre_T0_preparation_wall_seconds']}))
