"""Proposal-only static audit/freeze. No geometric algorithms or target records."""
from pathlib import Path
import ast,json,hashlib,sys
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=R/'data/fixed_handoff.json'
if len(sys.argv)>1 and sys.argv[1]=='verify':
 d=json.loads(p.read_text())
 for r in d['files']+d['inputs']:
  f=ROOT/r['path'];assert sha(f)==r['sha256'],r['path']
  if 'bytes' in r:assert f.stat().st_size==r['bytes'],r['path']
 print(json.dumps({'status':'all_fixed_references_match','files':len(d['files']),'inputs':len(d['inputs']),'sha256':sha(p),'numeric_executions':0,'model_executions':0}));sys.exit(0)
assert not p.exists(),'Fixed proposal may not be overwritten'
refs=json.loads((R/'data/inputs.json').read_text());assert len(refs)==10
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
required=['TARGET_COHERENCE_PROPOSAL.md','CONSTRAINT_TRACEABILITY.md','EVIDENCE_AND_PSEUDOCODE.md','DIRECTION_RECEIVED.md','SPEC.md','PLAN.md']
for n in required:assert len((R/'reports'/n).read_text())>100,n
for f in (R/'data').glob('*.json'):json.loads(f.read_text())
imports=[]
for f in (R/'scripts').glob('*.py'):
 for node in ast.walk(ast.parse(f.read_text(),filename=str(f))):
  if isinstance(node,ast.Import):imports.extend(a.name for a in node.names)
  if isinstance(node,ast.ImportFrom):imports.append(node.module)
assert set(imports)<={'pathlib','json','hashlib','sys','ast'},imports
state=json.loads((R/'data/state.json').read_text());assert all(state[k]==0 for k in ['numeric_execution_budget','numeric_executions','model_budget','model_executions'])
assert not state['new_geometry_computation'] and not state['proposal_rules_active'] and not state['production_parameters_written']
schema=json.loads((R/'data/evidence_schema_supplement_draft.json').read_text());assert schema['status']=='proposal_only_not_implemented_not_approved' and not schema['actual_geometry_records'] and schema['rule_count']==1 and len(schema['tables'])==11
facts=json.loads((R/'data/saved_facts.json').read_text());assert facts['bridge_surface_count']==1840 and sum(facts['side_segment_counts'].values())==18
assert facts['shared_start_endpoint']['XY_fields_equal'] and not facts['shared_start_endpoint']['Z_fields_equal'] and facts['shared_start_endpoint']['residual_not_calculated']
manifest=json.loads((R/'data/reference_manifest.json').read_text());assert manifest['inputs']==refs and manifest['new_target_records']==[]
audit={'status':'static_proposal_checks_passed','input_hashes':len(refs),'schema_tables':len(schema['tables']),'required_reports':required,'script_imports':sorted(set(imports)),'saved_fields_only':True,'no_new_target_or_geometry':True,'numeric_executions':0,'model_executions':0,'C_rule_review':'pending','A_rule_budget_decision':'pending','limit':'file/structure completeness only, not full bridge feasibility'}
(R/'data/static_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
exclude={'data/fixed_handoff.json','logs/02_audit_freeze.log','logs/03_verify_handoff.log','logs/04_sync.log','logs/05_lesson.log'}
files=[]
for f in sorted(R.rglob('*')):
 if not f.is_file() or str(f.relative_to(R)) in exclude:continue
 assert f.suffix in {'.py','.md','.json','.log'},str(f)
 files.append({'path':str(f.relative_to(ROOT)),'sha256':sha(f),'bytes':f.stat().st_size})
d={'task':state['task'],'role':'B_SURFACE','status':'fixed_proposal_only_pending_P_C_A','numeric_budget':0,'numeric_executions':0,'model_budget':0,'model_executions':0,'B41_prior_used':1,'B41_prior_reset':False,'method_count':1,'rules_active':False,'new_targets_created':0,'geometry_implementation_created':False,'main_proposal':'reports/TARGET_COHERENCE_PROPOSAL.md','traceability':'reports/CONSTRAINT_TRACEABILITY.md','schema_and_pseudocode':'reports/EVIDENCE_AND_PSEUDOCODE.md','schema':'data/evidence_schema_supplement_draft.json','files':files,'inputs':refs,'C':'pending_rule_review','A':'pending_one_rule_and_budget_decision','registry_owner':'P','excluded_live_logs':sorted(exclude-{'data/fixed_handoff.json'})};p.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'files':len(files),'inputs':len(refs),'refs':len(files)+len(refs),'sha256':sha(p),'numeric_executions':0,'model_executions':0,'new_targets_created':0},indent=2))
