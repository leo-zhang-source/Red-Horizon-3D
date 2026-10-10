from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import command_hash
r=json.loads((RUN/'data/registration_extract.json').read_text());r['task_id']='B38_REOPEN_EXTRACT_R2';r['argv'][-1]=str((RUN/'scripts/extract_check_r2.py').relative_to(ROOT));r['task']['commands_sha256']=[command_hash(r['argv'])]
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
files=['scripts/extract_check.py','data/registration_extract.json','data/actual_geometry.json','data/actual_pose_matrices.json','data/reopened_snapshot.json','data/support_topology.json','data/reopen_check.json','logs/08_registered_reopen_extract.log']
evidence=[ref(RUN/p) for p in files];(RUN/'data/failed_extraction_evidence.json').write_text(json.dumps(evidence,indent=2));r['task']['inputs'] +=evidence+[ref(RUN/p) for p in ['scripts/extract_check_r2.py','reports/CHECK_SCOPE_REPAIR.md','data/failed_extraction_evidence.json']];r['task']['task_evidence']=ref(RUN/'reports/CHECK_SCOPE_REPAIR.md');r['note']='P explicitly dispatched one read-only check scope repair; no model or frozen-output writes. All new outputs *_r2.json.'
for v in r['task']['inputs']:assert hashlib.sha256((ROOT/v['path']).read_bytes()).hexdigest()==v['sha256'],v['path']
ast.parse((RUN/'scripts/extract_check_r2.py').read_text());(RUN/'data/registration_extract_r2.json').write_text(json.dumps(r,indent=2));print('REQUEST',ref(RUN/'data/registration_extract_r2.json'));print('FROZEN_FAILED_EVIDENCE',len(evidence),'BOUND_INPUTS',len(r['task']['inputs']))
