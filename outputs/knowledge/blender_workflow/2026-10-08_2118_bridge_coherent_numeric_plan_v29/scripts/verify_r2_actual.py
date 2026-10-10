from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48';R=B/'workfiles/registration_r2'
def read(n):return json.loads((R/'data'/n).read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
r=read('registration_request.json');s=read('supervisor_result.json');sf=read('supervisor_finished.json');wf=read('worker_finalization.json');n=read('numeric_result.json');failure=read('first_failure.json')
assert sha(R/'data/registration_request.json')=='605884723e3f7ad99f191d8acd9b9bfc1f631c9810686f3e187ea39237da533f'
assert sf['supervisor_result_sha256']==sha(R/'data/supervisor_result.json') and wf['numeric_result_sha256']==sha(R/'data/numeric_result.json')
assert s['status']=='not_completed' and s['worker_exit_code']==1 and s['stop'] is None and not s['exceptions'] and not s['input_mismatches_before'] and not s['input_mismatches_after']
assert failure==n['first_failure'] and failure['category']=='RESOURCE_STOP' and failure['code']=='evidence_size_limit' and failure['phase']=='bridge_parameter_arrangement'
assert n['completed']==['fixed_inventory_and_derived_references'] and set(n['unperformed'])==set(r['worker_required_stages'])-set(n['completed'])
refs=r['inputs']+r['scripts']+r['scope_records']+r['runtime_dependencies']
for ref in refs: assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
marker=json.loads((ROOT/r['exclusive_marker']).read_text());assert marker['numeric_execution']==1 and marker['registration_sha256']==sha(R/'data/registration_request.json')
out={'status':'verified_bounded_resource_stop_not_geometry_failure','first_failure':failure,'worker_observed_seconds':s['completion_gate']['worker_observed_elapsed_seconds'],'supervisor_after_final_saves_seconds':s['elapsed_after_final_saves_seconds'],'peak_tree_rss_bytes':s['sampled_peak_tree_rss_bytes'],'current_bindings':len(refs),'completed':n['completed'],'unperformed':n['unperformed'],'used_numeric':1,'remaining_numeric':0,'old_B41_used':1,'model':0,'result_refs':[{'path':str((R/'data'/q).relative_to(ROOT)),'sha256':sha(R/'data'/q)} for q in ['numeric_result.json','first_failure.json','worker_finalization.json','supervisor_result.json','supervisor_finished.json']]};(P/'data/R2_actual_result_integrity.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
