from pathlib import Path
import datetime,hashlib,json,os,subprocess,sys,time,traceback
B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file());R=B/'data/review';C=B/'scripts/candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
group=sys.argv[1];start=time.monotonic();freeze=load(B/'data/author/freeze_initial.json');before={n:sha(ROOT/p) for n,p in freeze['source_paths'].items()};assert before==freeze['source_hashes'];checks=[];calls=[];passed=False;error=None
try:
 if group=='1':
  for case in ['mismatch','missing','oserror','unchanged']:
   s=time.monotonic();p=subprocess.run([sys.executable,'-B',str(R/'private_cases.py'),case],capture_output=True,text=True,timeout=max(.1,6.6-(time.monotonic()-start)));calls.append({'case':case,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'elapsed_s':time.monotonic()-s});assert p.returncode==0,(case,p.stderr,p.stdout)
  checks=[{'name':c['case'],'passed':True} for c in calls]
 elif group=='2':
  p=subprocess.run([sys.executable,'-B',str(R/'sync_cases.py')],capture_output=True,text=True,timeout=2.7);calls.append({'case':'sync','exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});assert p.returncode==0,(p.stdout,p.stderr)
 passed=True
except BaseException as e:error=repr(e)
finally:
 after={n:sha(ROOT/p) for n,p in freeze['source_paths'].items()};passed=passed and after==before;result={'group':group,'passed':passed,'checks':checks,'calls':calls,'error':error,'source_hashes':before,'source_after':after,'elapsed_s':time.monotonic()-start,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save(R/('group'+group+'_result.json'),result);print(json.dumps({k:result[k] for k in ['group','passed','elapsed_s','error']}))
sys.exit(0 if passed else 1)
