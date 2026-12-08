from pathlib import Path
import contextlib,hashlib,importlib.util,io,json,os,subprocess,sys,time
B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file());R=B/'data/review';C=B/'scripts/candidate';sys.path[:0]=[str(C),str(ROOT/'tools')];start=time.monotonic();source=C/'project_journal.py';spec=importlib.util.spec_from_file_location('tested_journal',source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
fixture=R/'group2';fixture.mkdir(exist_ok=True);store=fixture/'store';store.mkdir();(fixture/'docs').mkdir();(fixture/'outputs').mkdir();(fixture/'runtime').mkdir();checks=[]
def ck(name,v):checks.append({'name':name,'passed':bool(v)});assert v,name
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
cases={'complete':True,'completed':True,'delivered':True,'validated':True,'analysis_complete':True,'stage1_complete':True,'failed-boundary-test-completed':True,'completed_failure_method_audit_no_candidate_or_repair_authorization':True,'completed_pending_playtest':True,'delivered_journal_subset_full_workflow_incomplete_production_paused':True,'completed_not_validated':True,'incomplete':False,'failed_incomplete_rolled_back':False,'closed_failed_incomplete_rolled_back':False,'failed_incomplete_not_installed':False,'not_completed':False,'not_validated':False,'not-delivered':False,'unvalidated':False,'autocomplete':False,'not_completed_not_validated':False,'COMPLETE':True,'xcompletedx':False,'':False}
registry={};expect=[]
for i,(status,want) in enumerate(cases.items()):
 ck('whole-token '+status,m.status_is_complete(status)==want);run='review_case_'+str(i);(fixture/'outputs'/run).mkdir();registry[run]={'status':status,'title':run,'primary_outputs':[]}
 if want:expect.append(run)
ck('wrong-type status rejected',all(not m.status_is_complete(v) for v in [None,True,1,[],{}]))
save(fixture/'docs/run_registry.json',{'runs':registry});save(store/'state.json',{'seen':['historical_seen'],'runs':['historical_run']});(store/'LESSONS.md').write_text('HISTORICAL LESSON\n');(store/'ERROR_LOG.md').write_text('HISTORICAL ERROR\n')
m.ROOT=fixture;sys.argv=[str(source),'--store',str(store),'sync','--runtime-dir',str(fixture/'runtime')]
with contextlib.redirect_stdout(io.StringIO()):ck('private sync executes',m.main()==0)
state=json.loads((store/'state.json').read_text());lesson=(store/'LESSONS.md').read_text();ck('exact positive run identities',set(state['runs'])==set(expect+['historical_run']));ck('historical seen and lesson preserved','historical_seen' in state['seen'] and lesson.startswith('HISTORICAL LESSON\n'));ck('historical errors unchanged',(store/'ERROR_LOG.md').read_text()=='HISTORICAL ERROR\n');ck('original status recorded',all(status in lesson for status,want in cases.items() if want));ck('metadata not acceptance explanation','不代表验收通过' in lesson)
before={p.name:p.read_bytes() for p in store.glob('*') if p.is_file() and p.name!='journal.lock'}
with contextlib.redirect_stdout(io.StringIO()):ck('second sync executes',m.main()==0)
ck('second sync no historical rewrite',all((store/name).read_bytes()==raw for name,raw in before.items()))
# Real candidate CLI ordinary run, unchanged real guard/helper, private store.
log=B/'logs/review/group2_ordinary.log';env={**os.environ,'PYTHONPATH':str(C)+os.pathsep+str(ROOT/'tools')};argv=[sys.executable,'-B',str(source),'--store',str(fixture/'ordinary_store'),'run','--log',str(log),'--timeout','1','--',sys.executable,'-c','print("P52 ordinary compatibility")'];p=subprocess.run(argv,capture_output=True,text=True,timeout=1.5,env=env);ck('real ordinary CLI compatibility',p.returncode==0 and log.read_text().strip()=='P52 ordinary compatibility')
save(fixture/'result.json',{'passed':True,'checks':checks,'cases':cases,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'ordinary_cli':{'argv':argv,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr},'elapsed_s':time.monotonic()-start});print(json.dumps({'passed':True,'checks':len(checks),'elapsed_s':time.monotonic()-start}))
