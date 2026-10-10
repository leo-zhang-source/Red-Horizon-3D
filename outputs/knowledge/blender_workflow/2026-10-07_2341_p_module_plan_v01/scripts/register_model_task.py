"""P metadata registration only. Does not invoke Blender or author model code."""
from pathlib import Path
import json,sys,hashlib,datetime
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import preflight,evidence_ok,command_hash
regpath=ROOT/sys.argv[1];reg=json.loads(regpath.read_text());task=reg['task'];tid=reg.get('task_id',reg.get('suggested_task_id'))
reviewpath=ROOT/sys.argv[2];review=json.loads(reviewpath.read_text())
assert review['registration_sha256']==hashlib.sha256(regpath.read_bytes()).hexdigest()
assert review['task_id']==tid and review['scope_review']=='accepted_for_bounded_execution'
cp=ROOT/'config/blender_workflow_control.json';c=json.loads(cp.read_text());prior=cp.read_text()
a=c['planning_assignments'][task['planning_assignment_id']]
assert a['status']=='released' and a['B_thread_id']==task['thread_id'] and task['role']=='B'
assert task['operation']=='module' and task['writes_model'] is True and task['write_scope']=='isolated_module'
assert task['planning_contract']==a['planning_contract'] and task['design_contract']==a['design_contract']
assert review['module_ids']==a['module_ids'] and review['output_root']==a['output_root']
assert all(evidence_ok(ROOT,x) for x in task['inputs']) and evidence_ok(ROOT,task['task_evidence'])
assert command_hash(reg['argv']) in task['commands_sha256']
assert tid not in c['tasks'], 'Use a new task ID for changed reviewed scripts'
c['tasks'][tid]=task;cp.write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
reason=preflight(ROOT,reg['argv'],ROOT/a['output_root']/'logs'/('preflight_'+tid+'.log'),tid)
if reason:
    cp.write_text(prior);raise RuntimeError(reason)
review.update(guard_preflight='passed',registered_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),model_execution='by B only, not executed by P')
reviewpath.write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'registered':tid,'preflight':'passed','execution':'not performed by P'}))
