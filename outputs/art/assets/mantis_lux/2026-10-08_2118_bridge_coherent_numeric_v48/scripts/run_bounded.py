"""Exact P registration required; one owned child process group, bounded wall/RSS, no retries."""
from pathlib import Path
import os,sys,json,time,subprocess,signal,traceback
from evidence import sha
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())

def save(name,value):
 p=R/'data'/name;t=p.with_suffix('.writing');t.write_text(json.dumps(value,indent=2)+'\n');os.replace(t,p)
def mismatches(refs):
 bad=[]
 for r in refs:
  p=Path(r['path']) if r.get('absolute') else ROOT/r['path']
  if not p.is_file() or sha(p)!=r['sha256']:bad.append(r['path'])
 return bad

def main():
 regpath=R/'data/registration_request.json';reg=json.loads(regpath.read_text());authorization=json.loads((R/'data/p_execution_authorization.json').read_text())
 assert authorization['task']=='P29_BRIDGE_COHERENT_NUMERIC' and authorization['registration_sha256']==sha(regpath) and authorization['authorized'] is True,'P immutable registration authorization required'
 assert reg['argv']==[sys.executable,'-B',str(R/'scripts/run_bounded.py')], 'registered outer argv mismatch'
 assert reg['worker_argv']==[sys.executable,'-B',str(R/'scripts/worker.py')], 'registered worker argv mismatch'
 refs=reg['inputs']+reg['scripts']+reg['scope_records']+reg['runtime_dependencies'];before=mismatches(refs)
 assert not before,repr(before)
 with (R/'data/execution_started.json').open('x') as f:json.dump({'task':reg['task'],'numeric_execution':1,'model_budget':0,'registration_sha256':sha(regpath),'authorization_sha256':sha(R/'data/p_execution_authorization.json'),'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},f,indent=2)
 P=json.loads((R/'data/parameters.json').read_text())['limits'];started=time.monotonic();child=None;peak=None;samples=0;stop=None;events=[];exceptions=[];stdout=None;samplefile=None;code=None
 def rss_tree():
  p=subprocess.run(['/bin/ps','-axo','pid=,ppid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=[]
  for line in p.stdout.splitlines():
   fields=line.split()
   if len(fields)!=3:raise RuntimeError('malformed_ps_row')
   rows.append(tuple(int(x) for x in fields))
  ids={os.getpid()}
  while True:
   more={pid for pid,ppid,rss in rows if ppid in ids}
   if more<=ids:break
   ids|=more
  if not any(pid==os.getpid() for pid,ppid,rss in rows):raise RuntimeError('supervisor_missing_in_ps')
  return sum(rss*1024 for pid,ppid,rss in rows if pid in ids),sorted(ids)
 def terminate(sig):
  if child is None:return
  try:os.killpg(child.pid,sig);events.append({'signal':int(sig),'sent':True,'owned_group':child.pid})
  except ProcessLookupError:events.append({'signal':int(sig),'sent':False,'reason':'already_exited'})
 def supervisor_signal(sig,frame):raise RuntimeError('supervisor_signal_'+str(sig))
 signal.signal(signal.SIGTERM,supervisor_signal)
 try:
  env=dict(os.environ);env.update(PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
  stdout=(R/'logs/worker.log').open('x');samplefile=(R/'data/resource_samples.jsonl').open('x')
  child=subprocess.Popen(reg['worker_argv'],cwd=ROOT,env=env,stdout=stdout,stderr=subprocess.STDOUT,start_new_session=True)
  while True:
   alive=child.poll() is None;elapsed=time.monotonic()-started
   try:rss,pids=rss_tree()
   except Exception as ex:stop={'reason':'RSS_monitor_failed','exception':repr(ex)};break
   observed=child.pid in pids;samples+=1
   if observed:peak=rss if peak is None else max(peak,rss)
   samplefile.write(json.dumps({'elapsed_seconds':elapsed,'rss_tree_bytes':rss,'pids':pids,'child_observed':observed,'alive_before_sample':alive})+'\n');samplefile.flush()
   if elapsed>=P['supervisor_seconds']:stop={'reason':'supervisor_wall','seconds':elapsed};break
   if rss>=P['early_rss_bytes']:stop={'reason':'supervisor_RSS','bytes':rss};break
   if child.poll() is not None:break
   time.sleep(P['rss_poll_seconds'])
 except BaseException as ex:exceptions.append({'exception':repr(ex),'traceback':traceback.format_exc()});stop=stop or {'reason':'supervisor_exception'}
 finally:
  if child is not None:
   if child.poll() is None:
    terminate(signal.SIGTERM)
    try:child.wait(timeout=2)
    except subprocess.TimeoutExpired:terminate(signal.SIGKILL);child.wait(timeout=2)
   code=child.poll()
  for f in (stdout,samplefile):
   if f is not None:f.close()
  after=mismatches(refs);result={'task':reg['task'],'status':'stopped' if stop or exceptions else ('completed' if code==0 else 'worker_first_failure'),'stop':stop,'exceptions':exceptions,'termination_events':events,'worker_exit_code':code,'worker_started':child is not None,'elapsed_seconds':time.monotonic()-started,'sampled_peak_tree_rss_bytes':peak,'peak_unknown':peak is None,'samples':samples,'rss_poll_seconds':P['rss_poll_seconds'],'rss_limitation':'process-tree samples; transient peaks between samples unmeasured; null if child never observed, never zero placeholder','input_mismatches_before':before,'input_mismatches_after':after,'overall_wall_seconds':1800,'overall_RSS_bytes':8*1024**3,'early_wall_seconds':P['supervisor_seconds'],'early_RSS_bytes':P['early_rss_bytes'],'numeric_executions':1,'model_budget':0,'automatic_retry':False};save('supervisor_result.json',result);print(json.dumps(result,indent=2))
 return 0 if code==0 and not stop and not exceptions and not after else 1
if __name__=='__main__':sys.exit(main())
