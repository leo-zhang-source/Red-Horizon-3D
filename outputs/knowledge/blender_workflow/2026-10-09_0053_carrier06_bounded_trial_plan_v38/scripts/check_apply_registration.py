from pathlib import Path
import json,hashlib
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];x=json.loads((P/'data/B57_apply_registration.json').read_text());c=json.loads((R/'config/blender_workflow_control.json').read_text());assert c['tasks'][x['task_id']]==x['task'];assert x['task_id'] in c['bounded_trial']['allowed_task_ids'];assert c['project_phase']=='user_paused'
for q in x['task']['inputs']:assert hashlib.sha256((R/q['path']).read_bytes()).hexdigest()==q['sha256'],q['path']
print('P38_B57_APPLY exact inputs/task/allowlist verified; production not executed by P')

import sys
sys.path.insert(0,str(R/'tools'))
from blender_workflow_guard import preflight
r=json.loads((R/x['request']['path']).read_text());assert preflight(R,r['worker_argv'],R/r['inner_log'],x['task_id']) is None
print('Exact inner Blender preflight pass; Blender not started by P')
