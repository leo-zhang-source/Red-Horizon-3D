from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import command_hash
r=json.loads((RUN/'data/registration_actual_checks.json').read_text());r['task_id']='B38_ACTUAL_NUMERIC_SCHEMA2';r['argv'][-1]=str((RUN/'scripts/run_actual_checks_schema2.py').relative_to(ROOT));r['task']['commands_sha256']=[command_hash(r['argv'])]
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
files=['reports/OUTPUT_SCHEMA_REPAIR.md','scripts/run_actual_checks_schema2.py','scripts/strict_json_schema.py','scripts/test_schema2_and_predicate_identity.py','data/schema2_copy_map.json','data/schema2_static_audit.json','logs/21_output_schema_and_AST_audit.log','data/self_intersections.json','logs/numeric_00_check_self_intersections.log','logs/numeric_01_check_motion_actual.log','logs/19_registered_actual_numeric_sequence.log','data/actual_check_sequence_started.json','data/actual_check_sequence.json','data/registration_actual_checks.json']
files+=['scripts/'+n+'_schema2.py' for n in json.loads((RUN/'data/schema2_copy_map.json').read_text())['scripts']]
r['task']['inputs'] +=[ref(RUN/p) for p in files];r['task']['task_evidence']=ref(RUN/'reports/OUTPUT_SCHEMA_REPAIR.md');r['note']='P-dispatched one output-only scalar serialization repair, all9 numerical predicate ASTs identical. Reuse fixed passed self-check, resume remaining9 stages once, bounded, new output/log names, no model or tolerance changes.'
for x in r['task']['inputs']:assert hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
for p in files:
 if p.endswith('.py'):ast.parse((RUN/p).read_text())
assert not (RUN/'data/registration_actual_checks_schema2.json').exists();(RUN/'data/registration_actual_checks_schema2.json').write_text(json.dumps(r,indent=2));print('REQUEST',ref(RUN/'data/registration_actual_checks_schema2.json'));print('BOUND_INPUTS',len(r['task']['inputs']))
