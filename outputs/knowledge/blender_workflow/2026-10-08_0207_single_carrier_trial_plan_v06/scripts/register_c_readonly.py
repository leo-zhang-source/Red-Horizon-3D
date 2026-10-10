"""P metadata registration of independently authored C tasks; never runs Blender."""
from pathlib import Path
import datetime
import hashlib
import json
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
sys.path.insert(0, str(ROOT))
from tools.blender_workflow_guard import preflight, evidence_ok, command_hash

reg_path = ROOT / sys.argv[1]
review_path = ROOT / sys.argv[2]
reg = json.loads(reg_path.read_text())
review = json.loads(review_path.read_text())
task = reg['task']
tid = reg['task_id']
cp = ROOT / 'config/blender_workflow_control.json'
prior = cp.read_text()
control = json.loads(prior)
assert review['task_id'] == tid
assert review['registration_sha256'] == hashlib.sha256(reg_path.read_bytes()).hexdigest()
assert review['scope_review'] == 'accepted_C_readonly_inspection'
assert task['role'] == 'C' and task['thread_id'] == control['C_thread']
assert task['operation'] in ['inspect', 'check', 'render']
assert task['writes_model'] is False
assert tid not in control['tasks'], 'Changed scripts require a new task ID'
assert all(evidence_ok(ROOT, ref) for ref in task['inputs'])
assert evidence_ok(ROOT, task['task_evidence'])
assert command_hash(reg['argv']) in task['commands_sha256']
if task.get('planning_contract'):
    assert evidence_ok(ROOT, task['planning_contract'])
    assert task['planning_contract'] in control['approved_planning_contracts']
output = (ROOT / review['output_root']).resolve()
assert output.is_relative_to((ROOT / 'outputs/art/assets/mantis_lux').resolve())
assert output.is_dir()
control['tasks'][tid] = task
cp.write_text(json.dumps(control, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
try:
    reason = preflight(ROOT, reg['argv'], output / 'logs' / ('preflight_' + tid + '.log'), tid)
    if reason:
        raise RuntimeError(reason)
except Exception:
    cp.write_text(prior, encoding='utf-8')
    raise
review.update(guard_preflight='passed', registered_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), execution='C only; P did not run Blender')
review_path.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'registered': tid, 'preflight': 'passed', 'execution': 'not performed by P'}))
