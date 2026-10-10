from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
P=Path(__file__).resolve().parents[1]
C=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2146_c_neutral_preflight_independent_review_v01'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
rp=C/'data/registration_request_r2.json'; rh=sha(rp)
assert rh=='0ad99ac2ab0e093cb5431831527dee98367452e1c8024dbb6bb0e6d8a16799eb'
r=json.loads(rp.read_text()); rows=r['inputs']+r['scripts']+r['runtime_inputs']
for ref in rows: assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
assert r['supervisor_argv']==['/usr/bin/python3',str(C/'scripts/run_supervised_r2.py'),'--registration',str(rp)]
assert r['worker_argv']==['/usr/bin/python3',str(C/'scripts/worker_independent_r2.py'),'--registration',str(rp)]
assert (r['process_tree_seconds'],r['process_tree_bytes'],r['worker_seconds'],r['max_cells'],r['max_narrow_pairs'])==(300,3221225472,270,100000,2000000)
assert r['actual_geometry_runs_so_far']==0 and not r['automatic_retry']
assert not (C/'logs/09_independent_worker_r2.log').exists()
s=json.loads((ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/resource_schedule.json').read_text())
assert not s.get('heavy_slot') and not s.get('heavy_numeric_slot')
out={'registration_path':str(rp.relative_to(ROOT)),'registration_sha256':rh,'verified_bindings':len(rows),'argv':r['supervisor_argv'],'scope':'C independent 26 single meshes plus four ordered reference coordinates only','code_review':'all R1 geometry and supervisor plus complete R2 diff and terminal controls read; requested completion fixes resolved','actual_execution':False,'ready_for_single_heavy_registration':True}
(P/'data/C_R2_registration_verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out))
