"""Hash-only handoff; does not import or execute production numerical code."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
reg=json.loads((R/'data/registration_request.json').read_text());inputs=json.loads((R/'data/inputs.json').read_text());registered=inputs+reg['scripts']+reg['scope_records']+[reg['parameters'],reg['inputs_manifest']]
for q in registered:assert sha(ROOT/q['path'])==q['sha256'],q['path']
assert (R/'data/execution_started.json').exists()
assert json.loads((R/'data/state.json').read_text())['status']=='failed_stopped_no_retry'
exclude={'data/fixed_handoff.json','logs/12_freeze_handoff.log','logs/13_verify_fixed_handoff.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in exclude]
for q in files:assert not q['path'].endswith(('.blend','.glb','.obj','.fbx','.pyc')),q['path']
f={'task':reg['task'],'status':'failed_numeric_fixed_no_retry','numeric_execution_count':1,'numeric_execution_remaining':0,'model_budget':0,'files':files,'inputs':inputs,'registered_reference_count':len(registered),'registered_hashes_match':True,'excluded_live_audit_logs':sorted(exclude-{'data/fixed_handoff.json'}),'handoff':'reports/FAILURE_HANDOFF.md','C_status':'pending'}
(R/'data/fixed_handoff.json').write_text(json.dumps(f,indent=2)+'\n');print(json.dumps({'file_count':len(files),'input_count':len(inputs),'reference_count':len(files)+len(inputs),'registered_reference_count':len(registered),'fixed_handoff_sha256':sha(R/'data/fixed_handoff.json')},indent=2))
