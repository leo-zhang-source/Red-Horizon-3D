"""Static-only supervisor repair registration, retaining original request/script."""
from pathlib import Path
import sys,json,hashlib,ast,runpy
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(RUN/'scripts'))
runpy.run_path(str(RUN/'scripts/test_supervisor_support.py'),run_name='__main__')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
old=json.loads((RUN/'data/registration_front_checks.json').read_text());refs={q['path']:q for q in old['task']['inputs']}
for q in refs.values():assert sha(ROOT/q['path'])==q['sha256'],q['path']
for name in ['run_stage_sequence_r2.py','supervisor_support.py','test_supervisor_support.py','prepare_registration_r2.py']:
 p=RUN/'scripts'/name;ast.parse(p.read_text());refs[str(p.relative_to(ROOT))]=ref(p)
for p in [RUN/'reports/SUPERVISOR_R2.md',RUN/'data/supervisor_fixture_controls.json',RUN/'data/registration_front_checks.json']:refs[str(p.relative_to(ROOT))]=ref(p)
r=dict(old);task=dict(old['task']);r['task']=task;r['task_id']='B43_FRONT_PHYSICAL_CHECKS_R2';r['argv']=list(old['argv']);r['argv'][-1]=str(RUN/'scripts/run_stage_sequence_r2.py');task['inputs']=list(refs.values());task['commands_sha256']=[hashlib.sha256(json.dumps(r['argv'],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()];r['journal_log']=str((RUN/'logs/03_registered_front_checks_r2.log').relative_to(ROOT));r['repair_scope']='Supervision parsing/finally and before/after input SHA; geometry predicates and3scripts unchanged'
with (RUN/'data/registration_front_checks_r2.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps({'registration':ref(RUN/'data/registration_front_checks_r2.json'),'inputs':len(refs),'production_runs':0},indent=2))
