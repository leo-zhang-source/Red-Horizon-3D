from pathlib import Path
import json,time,hashlib,importlib.util,sys,contextlib,io,os
B=Path(__file__).resolve().parents[2];F=B/'data/author/initial';F.mkdir();began=time.monotonic();checks=[]
def load(name,path):
 compile(path.read_text(),str(path),'exec');s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def check(label,value):
 checks.append({'name':label,'passed':bool(value)})
 if not value:raise AssertionError(label)
R=load('author_runtime',B/'scripts/candidate/resource_runtime.py');J=load('author_journal',B/'scripts/candidate/project_journal.py');token=F/'token';token.write_bytes(b'initial');ident=R.sig(token);R.verify_binding_identities([(token,ident)]);check('same identity succeeds',True)
token.write_bytes(b'changed content')
try:R.verify_binding_identities([(token,ident)])
except R.Unknown:check('changed identity is Unknown',True)
else:check('changed identity is Unknown',False)
token.rename(F/'preserved_token')
try:R.verify_binding_identities([(token,ident)])
except R.Unknown:check('missing input is Unknown',True)
else:check('missing input is Unknown',False)
original=R.sig
try:
 def failing_stat(path):raise PermissionError('author synthetic stat error')
 R.sig=failing_stat
 try:R.verify_binding_identities([(token,ident)])
 except R.Unknown:check('stat OSError is Unknown',True)
 else:check('stat OSError is Unknown',False)
finally:R.sig=original
positive=['complete','completed','delivered','validated','analysis_complete','stage1_complete','failed-boundary-test-completed','completed_failure_method_audit','completed_pending_playtest','delivered_journal_subset_full_workflow_incomplete_production_paused','completed_not_validated','COMPLETE']
negative=['incomplete','closed_failed_incomplete_rolled_back','failed_incomplete_rolled_back','failed_incomplete_not_installed','not_completed','not_validated','not-delivered','unvalidated','autocomplete','not_completed_not_validated','prevalidated','not.complete']
for status in positive+negative:check('status '+status,J.status_is_complete(status)==(status in positive))
check('nonstring status false',J.status_is_complete(None) is False)
# Invoke the actual candidate sync function against only a private registry/store.
root=F/'private_root';(root/'docs').mkdir(parents=True);(root/'outputs').mkdir();store=root/'journal';store.mkdir();legacy=b'# Preserved earlier note\n';(store/'LESSONS.md').write_bytes(legacy);(store/'state.json').write_text(json.dumps({'seen':['historic_seen'],'runs':['historic_run']}));registry={}
for i,status in enumerate(positive+negative):
 name='status_'+str(i);batch=root/'outputs'/name;(batch/'reports').mkdir(parents=True);(batch/'reports/evidence.txt').write_text(status);registry[name]={'title':name,'status':status,'primary_outputs':['reports/evidence.txt']}
(root/'docs/run_registry.json').write_text(json.dumps({'runs':registry}));J.ROOT=root;oldargv=sys.argv;sys.argv=['project_journal.py','--store',str(store),'sync','--runtime-dir',str(root/'empty_runtime')]
try:
 with contextlib.redirect_stdout(io.StringIO()) as out:rc=J.main()
finally:sys.argv=oldargv
state=json.loads((store/'state.json').read_text());notes=(store/'LESSONS.md').read_text();check('private actual sync exit0',rc==0);check('only affirmative rows recorded',set(state['runs'])=={'historic_run'}|{'status_'+str(i) for i in range(len(positive))});check('old seen/runs retained','historic_seen' in state['seen'] and 'historic_run' in state['runs']);check('old note bytes prefix retained',notes.encode().startswith(legacy));check('original status included',all('登记原始状态：'+s in notes for s in positive));check('metadata not acceptance text included','不代表验收通过' in notes)
files=[*(B/'scripts/candidate').glob('*.py'),B/'scripts/tests/p52_probe_worker.py'];result={'passed':True,'checks':checks,'elapsed_s':time.monotonic()-began,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'workloads_started':0,'helper_tests':'direct function tests, not full registered execution/real CLI race evidence','sync_test':'actual candidate main with private ROOT/store/registry inside this test process','fixture_root':str(F)};(B/'data/author/initial_result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks),'elapsed_s':result['elapsed_s']}))
