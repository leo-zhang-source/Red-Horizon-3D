"""One registered execution; separate wall/RSS watchdog, no numerical retry."""
from pathlib import Path
import os,sys,json,time,subprocess,signal,hashlib,traceback
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());P=json.loads((R/'data/parameters.json').read_text());T=time.monotonic()
def write(name,data):
 p=R/'data'/name;t=p.with_suffix('.writing')
 with t.open('w') as f:json.dump(data,f,indent=2)
 os.replace(t,p)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def verify(refs):
 out=[]
 for q in refs:
  try:
   actual=sha(ROOT/q['path'])
   if actual!=q['sha256']:out.append({'path':q['path'],'actual_sha256':actual,'expected_sha256':q['sha256']})
  except Exception as e:out.append({'path':q['path'],'exception':repr(e)})
 return out
with (R/'data/execution_started.json').open('x') as f:json.dump({'task':P['assignment'],'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'argv':sys.argv,'numeric_execution':1,'model_budget':0,'parameters_sha256':sha(R/'data/parameters.json')},f,indent=2)
child=None;stdout=None;stderr=None;peak=None;samples=0;stop=None;measurements=[];termination=[];before=[];after=[];refs=[];exceptions=[];code=1

def rss_tree():
 p=subprocess.run(['/bin/ps','-axo','pid=,ppid=,rss='],capture_output=True,text=True,timeout=2,check=True)
 rows=[tuple(map(int,l.split())) for l in p.stdout.splitlines() if len(l.split())==3];ids={os.getpid()};changed=True
 while changed:
  more={pid for pid,ppid,rss in rows if ppid in ids};changed=not more<=ids;ids|=more
 if not any(pid==os.getpid() for pid,ppid,rss in rows):raise RuntimeError('watchdog_pid_missing_from_RSS_sample')
 return sum(rss*1024 for pid,ppid,rss in rows if pid in ids),sorted(ids)
def terminate(sig):
 if child is None:return
 try:os.killpg(child.pid,sig);termination.append({'signal':sig,'sent':True})
 except ProcessLookupError:termination.append({'signal':sig,'sent':False,'reason':'process_group_already_exited'})
 except Exception as e:termination.append({'signal':sig,'sent':False,'exception':repr(e)})
try:
 refs=json.loads((R/'data/inputs.json').read_text());reg=json.loads((R/'data/registration_request.json').read_text());refs=refs+reg['scripts']+reg['scope_records']+[reg['parameters'],reg['inputs_manifest']]
 before=verify(refs)
 if before:stop={'reason':'fixed_input_or_script_mismatch_before_worker'}
 else:
  env=dict(os.environ);env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
  stdout=(R/'logs/worker_stdout.log').open('x');stderr=(R/'logs/worker_stderr.log').open('x')
  child=subprocess.Popen([sys.executable,str(R/'scripts/validate_domains.py')],cwd=ROOT,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
  # Always request an initial sample; a fast child may already have exited and its peak stays unknown.
  while True:
   elapsed=time.monotonic()-T;alive_at_sample_start=child.poll() is None
   try:rss,pids=rss_tree()
   except Exception as e:stop={'reason':'RSS_watchdog_measurement_failed','exception':repr(e)};break
   samples+=1
   if child.pid in pids:peak=rss if peak is None else max(peak,rss)
   measurements.append({'elapsed_seconds':elapsed,'tree_rss_bytes':rss,'pids':pids,'child_observed':child.pid in pids,'alive_before_sample':alive_at_sample_start})
   if samples%20==1:write('resource_progress.json',{'peak_tree_rss_bytes_sampled':peak,'samples':samples,'recent_samples':measurements[-200:],'elapsed_seconds':elapsed})
   if len(measurements)>200:measurements=measurements[-200:]
   if elapsed>=P['watchdog_stop_seconds']:stop={'reason':'wall_guard','elapsed_seconds':elapsed};break
   if rss>=P['watchdog_stop_rss_bytes']:stop={'reason':'RSS_guard','tree_rss_bytes':rss};break
   if child.poll() is not None:break
   time.sleep(P['rss_poll_seconds'])
except BaseException as e:
 exceptions.append({'exception':repr(e),'traceback':traceback.format_exc()});stop=stop or {'reason':'watchdog_exception'}
finally:
 if child is not None:
  if child.poll() is None:
   terminate(signal.SIGTERM)
   try:child.wait(timeout=2)
   except subprocess.TimeoutExpired:
    terminate(signal.SIGKILL)
    try:child.wait(timeout=2)
    except Exception as e:exceptions.append({'wait_exception':repr(e)})
   except Exception as e:exceptions.append({'wait_exception':repr(e)})
  code=child.poll()
 for f in [stdout,stderr]:
  if f:
   try:f.close()
   except Exception as e:exceptions.append({'close_exception':repr(e)})
 try:after=verify(refs)
 except BaseException as e:exceptions.append({'final_hash_exception':repr(e)})
 result={'status':'stopped' if stop or exceptions else ('completed' if code==0 else 'worker_failed'),'worker_started':child is not None,'worker_exit_code':code,'stop':stop,'exceptions':exceptions,'termination_events':termination,'elapsed_seconds':time.monotonic()-T,'peak_tree_rss_bytes_sampled':peak,'peak_unknown':peak is None,'rss_samples':samples,'rss_poll_seconds':P['rss_poll_seconds'],'recent_samples':measurements[-200:],'ceiling_seconds':1800,'ceiling_tree_rss_bytes':8*1024**3,'early_wall_stop_seconds':P['watchdog_stop_seconds'],'early_RSS_stop_bytes':P['watchdog_stop_rss_bytes'],'monitoring_limit':'Sampled tree RSS, not a kernel hard residency cap. Null peak means child was never observed. Transient peaks between samples are unmeasured.','input_mismatches_before':before,'input_mismatches_after':after,'model_budget':0}
 write('watchdog_result.json',result);print(json.dumps(result,indent=2))
sys.exit(0 if code==0 and not stop and not exceptions and not before and not after else 1)
