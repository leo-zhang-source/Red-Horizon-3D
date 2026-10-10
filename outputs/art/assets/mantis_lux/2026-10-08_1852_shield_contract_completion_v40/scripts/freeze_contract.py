"""Freeze or verify hashes for the document-only handoff. No geometry calls."""
from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=R/'data/fixed_handoff.json'
if len(sys.argv)>1 and sys.argv[1]=='verify':
 packet=json.loads(p.read_text())
 for item in packet['files']+packet['inputs']:
  f=ROOT/item['path'];assert sha(f)==item['sha256'],item['path']
  if 'bytes' in item:assert f.stat().st_size==item['bytes'],item['path']
 print(json.dumps({'status':'all_fixed_references_match','files':len(packet['files']),'inputs':len(packet['inputs']),'refs':len(packet['files'])+len(packet['inputs']),'handoff_sha256':sha(p),'numeric_executions':0,'model_executions':0}))
else:
 assert not p.exists(),'Fixed handoff already exists; do not overwrite.'
 refs=json.loads((R/'data/inputs.json').read_text());audit=json.loads((R/'data/static_audit.json').read_text());state=json.loads((R/'data/state.json').read_text())
 assert audit['status']=='static_metadata_checks_passed'
 for q in refs:assert sha(ROOT/q['path'])==q['sha256'],q['path']
 excluded={'data/fixed_handoff.json','logs/05_freeze_contract.log','logs/06_verify_handoff.log','logs/07_sync.log','logs/08_lesson.log'}
 files=[{'path':str(f.relative_to(ROOT)),'sha256':sha(f),'bytes':f.stat().st_size} for f in sorted(R.rglob('*')) if f.is_file() and str(f.relative_to(R)) not in excluded]
 packet={'task':state['task'],'role':'B_SURFACE','status':'complete_document_draft_pending_P_C_A','numeric_execution_budget':0,'numeric_execution_count_this_task':0,'model_budget':0,'model_execution_count_this_task':0,'method_count':1,'technical_rules_active':False,'new_geometry_implementation':False,'main_contract':'reports/IMPLEMENTATION_CONTRACT_DRAFT.md','C_response':'reports/C_RESPONSE.md','schema':['reports/EVIDENCE_SCHEMA_DRAFT.md','data/evidence_schema_draft.json'],'proposed_error_budget_m':state['proposed_allocation_m'],'schema_table_count':22,'files':files,'inputs':refs,'C_testability_review':'pending','A_decision':'pending','registry_owner':'P','excluded_live_logs':sorted(excluded-{'data/fixed_handoff.json'})}
 p.write_text(json.dumps(packet,indent=2)+'\n')
 print(json.dumps({'files':len(files),'inputs':len(refs),'refs':len(files)+len(refs),'handoff_sha256':sha(p),'numeric_executions':0,'model_executions':0,'rules_active':False}))
