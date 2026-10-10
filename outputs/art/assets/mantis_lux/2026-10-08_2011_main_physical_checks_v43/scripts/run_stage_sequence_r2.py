"""One P-registered first3-stage sequence with exception-safe own-worker cleanup."""
from pathlib import Path
import sys,json,subprocess,time,os,signal,traceback
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
from supervisor_support import parse_ps,stop_owned_group,hash_inputs
request=json.loads((RUN/'data/registration_front_checks_r2.json').read_text());registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']];assert registered==request['task']
before=hash_inputs(ROOT,request['task']['inputs']);integrity={'before':before,'after':None}
with (RUN/'data/input_integrity_r2.json').open('x') as f:json.dump(integrity,f,indent=2)
assert not before['mismatches'],'Bound inputs differ before run'
with (RUN/'data/sequence_started_r2.json').open('x') as f:json.dump({'time':time.time(),'model_budget':0,'scope':'registered3front stages only','per_stage_seconds':300,'total_seconds':1200,'process_group_RSS_bytes':3*1024**3},f)
steps=['check_exact_source_coverage.py','check_interfaces.py','check_external_samples.py'];results=[];T=time.monotonic();sequence_exception=None;active=None

def interrupted(signum,frame):raise RuntimeError('Supervisor received signal '+str(signum))
signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
try:
 for index,name in enumerate(steps):
  log=RUN/'logs'/('stage_r2_%02d_'%index+name[:-3]+'.log');start=time.monotonic();peak=0;samples=0;reason=None;code=None;cleanup=[];stage_exception=None;active=None
  try:
   with log.open('x') as f:
    active=subprocess.Popen([sys.executable,str(RUN/'scripts'/name)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
    while active.poll() is None:
     try:
      ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=parse_ps(ps.stdout);rss=sum(r[2]*1024 for r in rows if r[1]==active.pid)
      if rss>0:peak=max(peak,rss);samples+=1
      elif active.poll() is None:reason='RSS unavailable for live process group'
     except (ValueError,subprocess.SubprocessError,OSError) as e:reason='RSS supervision unavailable: '+repr(e)
     if time.monotonic()-start>300:reason='per-stage300s'
     if time.monotonic()-T>1200:reason='whole-group1200s'
     if peak>3*1024**3:reason='process-group3GiB'
     if reason:print('RESOURCE_STOP',reason,file=f,flush=True);break
     time.sleep(.25)
  except BaseException as e:
   reason='supervisor exception: '+repr(e);stage_exception=traceback.format_exc()
  finally:
   # Any parser/OS/IO/signal/unexpected exception exits through this same cleanup.
   cleanup=stop_owned_group(active)
   if active is not None:code=active.wait()
  if log.exists():print(log.read_text(),flush=True)
  row={'stage':index+1,'script':name,'exit_code':code,'resource_stop':reason,'exception':stage_exception,'cleanup_actions':cleanup,'seconds':time.monotonic()-start,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'log':str(log.relative_to(ROOT))};results.append(row);print(json.dumps(row),flush=True)
  (RUN/'data/sequence_result_r2.json').write_text(json.dumps({'results':results,'seconds':time.monotonic()-T,'first_failure':name if code!=0 or reason else None,'front3_complete':len(results)==3 and code==0 and reason is None,'remaining5':'not_run; continuous_certificate_pending','model_writes':False,'no_automatic_retries':True},indent=2))
  if code!=0 or reason:break
except BaseException:
 sequence_exception=traceback.format_exc();print(sequence_exception,flush=True)
finally:
 stop_owned_group(active)
 integrity['after']=hash_inputs(ROOT,request['task']['inputs'])
 (RUN/'data/input_integrity_r2.json').write_text(json.dumps(integrity,indent=2))
 ok=len(results)==3 and all(r['exit_code']==0 and not r['resource_stop'] for r in results) and not integrity['after']['mismatches'] and sequence_exception is None
 (RUN/'data/sequence_result_r2.json').write_text(json.dumps({'results':results,'seconds':time.monotonic()-T,'front3_complete':ok,'sequence_exception':sequence_exception,'first_failure':next((r['script'] for r in results if r['exit_code']!=0 or r['resource_stop']),None),'input_hashes_before_after_equal':not integrity['before']['mismatches'] and not integrity['after']['mismatches'],'remaining5':'not_run; continuous_certificate_pending','model_writes':False,'no_automatic_retries':True},indent=2))
 print(json.dumps({'front3_complete':ok,'input_mismatches_after':integrity['after']['mismatches'],'results_count':len(results)}),flush=True)
raise SystemExit(0 if ok else 1)
