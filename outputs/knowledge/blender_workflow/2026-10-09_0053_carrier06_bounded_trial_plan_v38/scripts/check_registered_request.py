from pathlib import Path
import json,hashlib,sys
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());sys.path.insert(0,str(R/'tools'))
from blender_workflow_guard import preflight,command_hash
r=json.loads((R/sys.argv[1]).read_text());c=json.loads((R/'config/blender_workflow_control.json').read_text());t=c['tasks'][r['task_id']]
assert c['project_phase']=='user_paused' and r['task_id'] in c['bounded_trial']['allowed_task_ids']
for q in t['inputs']:
 h=hashlib.sha256()
 with (R/q['path']).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==q['sha256'],q['path']
assert all(command_hash(a) in t['commands_sha256'] for a in [r['outer_argv'],r['worker_argv']])
assert preflight(R,r['worker_argv'],R/r['inner_log'],r['task_id']) is None
print(json.dumps({'task':r['task_id'],'input_count':len(t['inputs']),'preflight':'pass','production_executed':False}))
