"""One P-registered bounded first3-stage sequence; no model and no hidden retries."""
from pathlib import Path
import sys,json,hashlib,subprocess,time,os,signal
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
request=json.loads((RUN/'data/registration_front_checks.json').read_text());registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']];assert registered==request['task']
for q in request['task']['inputs']:
 h=hashlib.sha256()
 with (ROOT/q['path']).open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 assert h.hexdigest()==q['sha256'],q['path']
with (RUN/'data/sequence_started.json').open('x') as f:json.dump({'time':time.time(),'model_budget':0,'scope':'registered3front stages only','per_stage_seconds':300,'total_seconds':1200,'process_group_RSS_bytes':3*1024**3},f)
steps=['check_exact_source_coverage.py','check_interfaces.py','check_external_samples.py'];results=[];T=time.monotonic()
for index,name in enumerate(steps):
 log=RUN/'logs'/('stage_%02d_'%index+name[:-3]+'.log');start=time.monotonic();peak=0;samples=0;reason=None
 with log.open('x') as f:
  proc=subprocess.Popen([sys.executable,str(RUN/'scripts'/name)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
  while proc.poll() is None:
   try:
    ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=[tuple(map(int,line.split())) for line in ps.stdout.splitlines() if line.strip()];rss=sum(r[2]*1024 for r in rows if r[1]==proc.pid)
    if rss>0:peak=max(peak,rss);samples+=1
    elif proc.poll() is None:reason='RSS unavailable for live process group'
   except (ValueError,subprocess.SubprocessError):reason='RSS supervision unavailable'
   if time.monotonic()-start>300:reason='per-stage300s'
   if time.monotonic()-T>1200:reason='whole-group1200s'
   if peak>3*1024**3:reason='process-group3GiB'
   if reason:
    print('RESOURCE_STOP',reason,file=f,flush=True)
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
     try:os.killpg(proc.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     proc.wait()
    break
   time.sleep(.25)
  code=proc.wait()
 print(log.read_text(),flush=True)
 row={'stage':index+1,'script':name,'exit_code':code,'resource_stop':reason,'seconds':time.monotonic()-start,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'log':str(log.relative_to(ROOT))};results.append(row)
 (RUN/'data/sequence_result.json').write_text(json.dumps({'results':results,'seconds':time.monotonic()-T,'first_failure':name if code or reason else None,'front3_complete':len(results)==3 and code==0 and reason is None,'remaining5':'not_run; continuous_certificate_pending','model_writes':False,'no_automatic_retries':True},indent=2));print(json.dumps(row),flush=True)
 if code or reason:raise SystemExit(1)
print('First3 front checks completed; continuous/internal/source_motion/entry/render not passed',flush=True)
