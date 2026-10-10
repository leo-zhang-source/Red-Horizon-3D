from pathlib import Path
import json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48';R=B/'workfiles/registration_r2'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=R/'data/registration_request.json';assert sha(p)=='605884723e3f7ad99f191d8acd9b9bfc1f631c9810686f3e187ea39237da533f';r=json.loads(p.read_text());refs=r['inputs']+r['scripts']+r['scope_records']+r['runtime_dependencies'];assert len(refs)==380
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
p0=B/'data/registration_request.json';assert sha(p0)==r['previous_request_sha256'];r0=json.loads(p0.read_text());old=r0['inputs']+r0['scripts']+r0['scope_records']+r0['runtime_dependencies'];assert len(old)==343
for x in old:assert sha(ROOT/x['path'])==x['sha256'],x['path']
assert r['exclusive_marker']==str((B/'data/execution_started.json').relative_to(ROOT)) and not (ROOT/r['exclusive_marker']).exists()
assert not (R/'data/p_execution_authorization.json').exists() and not list((R/'data/evidence').glob('*'))
assert r['argv']==[r['python']['path'],'-B',str(R/'scripts/run_bounded.py')] and r['worker_argv']==[r['python']['path'],'-B',str(R/'scripts/worker.py')]
assert r['current_limits']==r0['current_limits'] and r['expected_M_spec_sha256']==r0['expected_M_spec_sha256'] and r['method']==r0['method']
assert r['numeric_budget']==1 and r['numeric_executions_so_far']==r['model_budget']==r['Blender_budget']==r['render_budget']==0
assert r['old_B41_used']==1 and not r['retry'] and not r['old_budget_reset']
controls=json.loads((R/'data/static_controls.json').read_text());assert controls['count']==58 and all(x['status']=='passed' for x in controls['results'])
changes=[]
for f in (R/'scripts').glob('*.py'):
 ast.parse(f.read_text());prior=B/'scripts'/f.name
 if not prior.exists() or sha(f)!=sha(prior):changes.append(f.name)
expected={'check_coherent.py','check_representation.py','completion_gates.py','prepare_r2_metadata.py','prepare_registration.py','revision_controls.py','run_bounded.py','set_containment.py','verify_registration.py','worker.py'}
assert set(changes)==expected
schedule=json.loads((ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/resource_schedule.json').read_text());assert not schedule.get('heavy_slot') and not schedule.get('heavy_numeric_slot')
out={'registration_path':str(p.relative_to(ROOT)),'registration_sha256':sha(p),'R2_bindings':380,'R1_bindings_unchanged':343,'changed_scripts_read':sorted(changes),'synthetic_controls':58,'limits_unchanged':True,'scope':'one mathematical numeric construction and checks; no Blender/model/render','production_executions':0,'ready_for_exact_registration':True};(P/'data/R2_registration_review.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
