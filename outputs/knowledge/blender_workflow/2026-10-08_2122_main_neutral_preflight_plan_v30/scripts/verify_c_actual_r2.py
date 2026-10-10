from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];C=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2146_c_neutral_preflight_independent_review_v01'
r=json.loads((C/'data/independent_supervisor_result_r2.json').read_text());i=json.loads((C/'data/independent_input_integrity_r2.json').read_text());n=json.loads((C/'data/independent_result.json').read_text());reg=json.loads((C/'data/registration_request_r2.json').read_text())
assert r['completed'] and r['worker_exit_code']==0 and r['stop_reason'] is None and r['before_after_inputs_equal']
assert r['seconds']<=300 and r['worker_seconds_observed']<=270 and r['peak_supervisor_plus_worker_RSS_bytes']<=3221225472
assert len(i['before'])==len(i['after'])==14 and all(x['same'] for x in i['before']+i['after'])
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
for ref in reg['inputs']+reg['scripts']+reg['runtime_inputs']:assert sha(ROOT/ref['path'])==ref['sha256']
assert n['status']=='complete_independent_single_mesh_review' and n['first_failure'] is None and not n['unperformed']
assert len(n['mesh_checks'])==26 and len(n['coordinate_checks'])==4 and n['total_possible_pairs']==2023284 and n['total_narrow_pairs']==84291
assert n['global_cells_used']<=100000
out={'supervisor':r,'mesh_count':26,'reference_count':4,'pair_count':n['total_possible_pairs'],'narrow_count':n['total_narrow_pairs'],'global_cells':n['global_cells_used'],'input_bindings':14,'scope':'C independent single-mesh neutral only; full fixed report pending','artifact_refs':[{'path':str((C/'data'/f).relative_to(ROOT)),'sha256':sha(C/'data'/f)} for f in ['independent_supervisor_result_r2.json','independent_result.json','independent_input_integrity_r2.json']]}
(P/'data/C_actual_result_integrity.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
