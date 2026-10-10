from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda p:json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
reg=load(R/'data/diagnostic_registration.json');bad=[q['path'] for q in reg['input_refs'] if sha(ROOT/q['path'])!=q['sha256']];assert not bad,bad
D=load(R/'data/incident_trace.json');assert D['status']=='expected_failed_assertion_reproduced_and_stopped';assert D['spread_m']==.07573994237563397 and D['unchanged_threshold_m']==.0001;assert D['incident_source_indices_unique']==[48,49];assert len(D['incident_cells'])==2;assert [(c['cell_id'],c['selection_branch'],c['selected_source_index']) for c in D['incident_cells']]==[('root.cell.0020','nearest',48),('root.cell.0021','nearest',49)];assert all(c['polygon']['geometry'] and c['dense_world_ring'] and c['source_memberships'] and c['incident_edges'] for c in D['incident_cells']);assert [q['line_index'] for q in D['unrepresented_line_metadata']]==[6,31,37,46];assert not D['input_hash_mismatches_after'];assert not D['model_created'] and not D['alternative_algorithm_executed'] and not D['compiler_advanced_past_assertion']
assert not (R/'data/compiled_mesh.json').exists();assert not list(R.rglob('*.blend'))
oldchecks={}
for batch in ['2026-10-08_1723_shield_domain_diagnosis_v33','2026-10-08_0354_shield_final_correction_v30','2026-10-08_0259_shield_local_bridge_proposal_v27']:
 p=ROOT/'outputs/art/assets/mantis_lux'/batch/'data/fixed_handoff.json';f=load(p);refs=f['files']+f['inputs'];errors=[q['path'] for q in refs if sha(ROOT/q['path'])!=q['sha256']];assert not errors,errors;oldchecks[batch]=len(refs)
images=['root_context.png','node_local.png','node_rounding.png','sliver_detail.png'];assert all((R/'previews/final'/x).is_file() for x in images)
s=load(R/'data/state.json');assert s['model_budget']==0 and s['combined_diagnostic_executions']==2 and s['this_task_diagnostic_executions']==1
out={'status':'local trace and delivery references verified; method untested; model absent','registered_refs_verified':len(reg['input_refs']),'prior_fixed_references_verified':oldchecks,'two_cells_complete':True,'original_assertion_preserved':True,'four_none_entries_reported':True,'final_diagrams':images,'model_budget':0,'combined_diagnostic_executions':2,'input_mismatches':bad};(R/'data/final_validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
