from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
reg=json.loads((R/'data/diagnostic_registration.json').read_text());bad=[q['path'] for q in reg['input_refs'] if sha(ROOT/q['path'])!=q['sha256']];assert not bad,bad
assert not (R/'data/incident_trace.json').exists();assert not (R/'data/compiled_mesh.json').exists();assert not list(R.rglob('*.blend'))
exclude={'data/fixed_handoff.json','logs/05_freeze_failure.log','logs/06_verify_failure.log'};files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in exclude and '__pycache__' not in p.parts and p.name!='.DS_Store'];inputs=json.loads((R/'data/inputs.json').read_text());d={'task':'P14_SHIELD_DOMAIN_DIAGNOSIS','status':'expected original assertion reproduced; complete provenance output failed; no retry','files':files,'inputs':inputs,'primary_report':'reports/DIAGNOSTIC_FAILURE.md','diagnostic_executions':1,'diagnostic_budget_remaining':0,'model_budget':0,'candidate':None,'incident_trace':None,'draw_trace_executed':False,'replacement_method_proposed':False,'missing_deliverables':['complete incident trace','evidence diagrams','one trace-supported replacement method and full-domain validation plan'],'registered_input_mismatches':bad,'excluded_self_references_or_unfinished_logs':sorted(exclude),'next_action':'P decides whether a separately bounded instrumentation repair may run; no automatic diagnostic retry or model execution'};p=R/'data/fixed_handoff.json';p.write_text(json.dumps(d,indent=2));print(json.dumps({'sha256':sha(p),'files':len(files),'inputs':len(inputs),'references':len(files)+len(inputs)},indent=2))
