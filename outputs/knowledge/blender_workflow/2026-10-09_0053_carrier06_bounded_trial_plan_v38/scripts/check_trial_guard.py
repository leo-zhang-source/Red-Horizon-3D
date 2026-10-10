from pathlib import Path
import json,sys,hashlib
from unittest.mock import patch
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());sys.path.insert(0,str(ROOT/'tools'))
from blender_workflow_guard import preflight,command_hash
P=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'config/blender_workflow_control.json').read_text());old_ids=list(d['tasks']);cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--background'];e={'path':str((P/'reports/TASK_CONTRACT.md').relative_to(ROOT)),'sha256':hashlib.sha256((P/'reports/TASK_CONTRACT.md').read_bytes()).hexdigest()}
task={'operation':'inspect','role':'P','thread_id':d['P_thread'],'scope_revision':d['scope_revision'],'writes_model':False,'commands_sha256':[command_hash(cmd)],'task_evidence':e,'inputs':[e]};d['tasks']['P38_LITERAL_GUARD']=task
d['bounded_trial']={'active':True,'hard_stop_at':'2026-10-09T01:53:48-07:00','allowed_task_ids':['P38_LITERAL_GUARD'],'authorization_evidence':e}
original=Path.read_text
checks=[]
def read(p,*a,**kw):return json.dumps(d) if p==ROOT/'config/blender_workflow_control.json' else original(p,*a,**kw)
with patch.object(Path,'read_text',read):
 for i in old_ids:
  assert 'outside' in preflight(ROOT,cmd,P/'logs/test.log',i);checks.append('old_denied:'+i)
 assert preflight(ROOT,cmd,P/'logs/test.log','P38_LITERAL_GUARD') is None;checks.append('allowed_registered_inspect')
 assert preflight(ROOT,cmd+['--version'],P/'logs/test.log','P38_LITERAL_GUARD');checks.append('changed_argv_denied')
 d['bounded_trial']['hard_stop_at']='2026-10-09T00:00:00-07:00';assert 'deadline' in preflight(ROOT,cmd,P/'logs/test.log','P38_LITERAL_GUARD');checks.append('expired_denied')
 d['bounded_trial']['active']=False;assert preflight(ROOT,cmd,P/'logs/test.log','P38_LITERAL_GUARD');checks.append('paused_denied')
(P/'data/guard_checks.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'Blender_started':False},indent=2)+'\n');print(json.dumps({'passed':len(checks),'old_tasks_denied':len(old_ids),'Blender_started':False}))
