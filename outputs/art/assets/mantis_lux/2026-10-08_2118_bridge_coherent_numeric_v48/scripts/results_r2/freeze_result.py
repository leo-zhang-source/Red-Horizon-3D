"""Freeze already-finished files and external references; no execution or geometry."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());B=next(p for p in Path(__file__).resolve().parents if (p/'data/dispatch.json').is_file());R=B/'workfiles/registration_r2'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def record(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 target=B/'data/final_handoff_r2.json';assert not target.exists()
 reg=json.loads((R/'data/registration_request.json').read_text());audit=json.loads((B/'data/result_integrity_r2.json').read_text());assert audit['status']=='read_only_integrity_passed_geometry_not_rechecked'
 registered=reg['inputs']+reg['scripts']+reg['scope_records']+reg['runtime_dependencies']
 for ref in registered:
  p=Path(ref['path']) if ref.get('absolute') else ROOT/ref['path'];assert sha(p)==ref['sha256'],ref['path']
 skip={'data/final_handoff_r2.json','logs/12_freeze_result_r2.log','logs/13_verify_final_handoff_r2.log'}
 files=[]
 for p in sorted(B.rglob('*')):
  if not p.is_file() or str(p.relative_to(B)) in skip or p.name=='.DS_Store' or '__pycache__' in p.parts or p.suffix=='.pyc':continue
  files.append(record(p))
 local={r['path'] for r in files};external={r['path']:r for r in registered if r['path'] not in local}
 for suffix in ['data/R2_execution_registration.json','reports/P_POSTRUN_CLOCK_LIMITATION.md']:
  p=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2118_bridge_coherent_numeric_plan_v29'/suffix;ref=record(p);external[ref['path']]=ref
 packet={'task':'P29_BRIDGE_COHERENT_NUMERIC','role':'B_SURFACE','revision':'R2','status':'actual_resource_stop_fixed_pending_C','numeric_executions':1,'numeric_budget_remaining':0,'R1_executions':0,'R2_executions':1,'prior_B41_executions':1,'prior_budget_reset':False,'model_executions':0,'Blender_executions':0,'render_executions':0,'first_failure':audit['first_failure'],'completed':audit['completed'],'unperformed':audit['unperformed'],'registration_sha256':sha(R/'data/registration_request.json'),'registered_bindings_verified':len(registered),'result_report':'reports/RESULT_R2.md','result_integrity':'data/result_integrity_r2.json','worker_receipt_clock_limitation':audit['clock_documentation'],'resource':audit['resource'],'files':files,'inputs':sorted(external.values(),key=lambda r:r['path']),'geometry_recomputed_during_handoff':False,'automatic_retry':False,'C_review':'pending','next':'P to C independent read-only actual-result review; no new execution authority'}
 target.write_text(json.dumps(packet,indent=2)+'\n')
 print(json.dumps({'fixed_handoff_sha256':sha(target),'files':len(files),'external_inputs':len(external),'unique_references':len(files)+len(external),'registered_bindings_unchanged':len(registered),'numeric_executions':1,'additional_geometry_executions':0,'status':packet['status']},indent=2))
if __name__=='__main__':main()
