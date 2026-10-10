from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import command_hash
r=json.loads((RUN/'data/registration_extract_r2.json').read_text());r['task_id']='B38_REOPEN_EXTRACT_R3';r['argv'][-1]=str((RUN/'scripts/extract_check_r3.py').relative_to(ROOT));r['task']['commands_sha256']=[command_hash(r['argv'])]
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
files=['scripts/extract_check_r3.py','scripts/reference_identity.py','scripts/static_schema_replay.py','reports/CHECK_SCOPE_REPAIR_R3.md','data/static_schema_replay.json','logs/13_static_schema_identity_replay.log','scripts/extract_check_r2.py','data/registration_extract_r2.json','logs/12_registered_reopen_r2.log']
r['task']['inputs'] +=[ref(RUN/p) for p in files];r['task']['task_evidence']=ref(RUN/'reports/CHECK_SCOPE_REPAIR_R3.md');r['note']='P explicitly dispatched one read-only type/schema repair after R2 failed. 22identities+168negative controls statically replayed. No model/frozen writes; only new_r3.json.'
for v in r['task']['inputs']:assert hashlib.sha256((ROOT/v['path']).read_bytes()).hexdigest()==v['sha256'],v['path']
for s in ['extract_check_r3.py','reference_identity.py']:ast.parse((RUN/'scripts'/s).read_text())
assert not (RUN/'data/registration_extract_r3.json').exists();(RUN/'data/registration_extract_r3.json').write_text(json.dumps(r,indent=2));print('REQUEST',ref(RUN/'data/registration_extract_r3.json'));print('BOUND_INPUTS',len(r['task']['inputs']))
