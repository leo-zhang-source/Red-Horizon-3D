"""R2 static binding and synthetic deadline fixtures only."""
from pathlib import Path
import ast,sys,json,hashlib,subprocess,os
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,x):
    with (RUN/'data'/n).open('x') as f:json.dump(x,f,indent=2)
r=json.loads((RUN/'data/registration_neutral.json').read_text())
inputs={x['path']:x for x in r['task']['inputs']}
for x in inputs.values():assert sha(ROOT/x['path'])==x['sha256'],x['path']
fixture=subprocess.run([sys.executable,str(RUN/'scripts/test_audit_deadline.py')],capture_output=True,text=True,timeout=30,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
write('deadline_fixture_result.json',json.loads(fixture.stdout))
asts={}
for p in (RUN/'scripts').glob('*.py'):asts[p.name]=len(list(ast.walk(ast.parse(p.read_text()))));inputs[str(p.relative_to(ROOT))]=ref(p)
write('static_audit_r2.json',{'AST':asts,'production_geometry_runs':0,'Blender_runs':0,'R1_preserved':ref(RUN/'data/registration_neutral.json'),'deadline_fixture_pass':json.loads(fixture.stdout)['passed']})
for p in [RUN/'reports/R2_DEADLINE_REPAIR.md',RUN/'data/registration_neutral.json',RUN/'data/deadline_fixture_result.json',RUN/'data/static_audit_r2.json',RUN/'data/state_prepared.json']:
    inputs[str(p.relative_to(ROOT))]=ref(p)
argv=[r['argv'][0],str(RUN/'scripts/run_neutral_supervised_r2.py')];worker=[r['argv'][0],str(RUN/'scripts/worker_neutral_r2.py')]
r['task_id']='B49_JSON_NEUTRAL_PREFLIGHT_R2';r['argv']=argv;r['worker_argv']=worker;r['task']['inputs']=list(inputs.values());r['task']['commands_sha256']=[hashlib.sha256(json.dumps(a,ensure_ascii=False,separators=(',',':')).encode()).hexdigest() for a in [argv,worker]]
r['journal_log']=str((RUN/'logs/05_registered_neutral_r2.log').relative_to(ROOT));r['deadline_note']='worker270s includes independent audit; final worker_finished gate required'
write('registration_neutral_r2.json',r)
print(json.dumps({'request':ref(RUN/'data/registration_neutral_r2.json'),'inputs':len(inputs),'runtime_inputs':len(r['runtime_inputs']),'deadline_fixtures':json.loads(fixture.stdout)['passed'],'production_runs':0},indent=2))
