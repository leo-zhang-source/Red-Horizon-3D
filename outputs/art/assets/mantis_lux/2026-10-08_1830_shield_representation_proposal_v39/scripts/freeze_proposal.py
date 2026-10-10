"""B39 static delivery audit only: AST syntax, hashes, immutable proposal packet."""
from pathlib import Path
import ast,json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
refs=json.loads((R/'data/inputs.json').read_text());bad=[q['path'] for q in refs if sha(ROOT/q['path'])!=q['sha256']];assert not bad,bad
for p in (R/'scripts').glob('*.py'):ast.parse(p.read_text(),filename=str(p))
required=['SPEC.md','PLAN.md','SOURCE_LINEAGE.md','METHOD_PROPOSAL.md','RULE_CHANGE_PROPOSAL.md','VALIDATION_PLAN.md']
for name in required:assert (R/'reports'/name).is_file(),name
state=json.loads((R/'data/state.json').read_text());assert state['numeric_execution_count_this_task']==0 and state['model_execution_count_this_task']==0
exclude={'data/fixed_handoff.json','logs/05_freeze_proposal.log','logs/06_verify_handoff.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in exclude]
for q in files:assert not q['path'].endswith(('.blend','.glb','.fbx','.obj','.png','.pyc')),q['path']
packet={'task':state['task'],'role':'B_SURFACE','status':'proposal_only_pending_P_C_A','numeric_execution_count_this_task':0,'numeric_execution_budget':0,'model_execution_count_this_task':0,'model_budget':0,'method_count':1,'technical_rules_active':False,'source_lineage':'reports/SOURCE_LINEAGE.md','main_method':'reports/METHOD_PROPOSAL.md','rule_amendment':'reports/RULE_CHANGE_PROPOSAL.md','future_validation_plan':'reports/VALIDATION_PLAN.md','files':files,'inputs':refs,'metadata_only_static_checks':True,'C_proposal_review':'pending','A_amendment_decision':'pending','excluded_live_audit_logs':sorted(exclude-{'data/fixed_handoff.json'})}
(R/'data/fixed_handoff.json').write_text(json.dumps(packet,indent=2)+'\n')
print(json.dumps({'files':len(files),'inputs':len(refs),'refs':len(files)+len(refs),'input_mismatches':bad,'handoff_sha256':sha(R/'data/fixed_handoff.json'),'numeric_executions':0,'model_executions':0,'new_geometry_implementation':False},indent=2))
