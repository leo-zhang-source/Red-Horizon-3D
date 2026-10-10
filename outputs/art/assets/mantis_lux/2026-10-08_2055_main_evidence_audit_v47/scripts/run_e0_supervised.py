"""One journal-wrapped and explicitly guarded60s neutral metadata capture."""
from pathlib import Path
import sys,json,subprocess,time,os,signal,traceback
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];B43=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43'
sys.path.insert(0,str(B43/'scripts'));from supervisor_support import parse_ps,stop_owned_group,hash_inputs
sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import preflight,command_hash
request=json.loads((RUN/'data/registration_e0.json').read_text());registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']];assert registered==request['task'];assert command_hash(request['argv']) in registered['commands_sha256']
allrefs=request['task']['inputs']+request['runtime_inputs'];integrity={'before':hash_inputs(ROOT,allrefs),'after':None}
with (RUN/'data/e0_input_integrity.json').open('x') as f:json.dump(integrity,f,indent=2)
assert not integrity['before']['mismatches'],'Input/runtime SHA mismatch'
log=RUN/'logs/03_e0_blender_capture.log';reason=preflight(ROOT,request['blender_argv'],log,request['task_id']);assert reason is None,reason
with (RUN/'data/e0_supervisor_started.json').open('x') as f:json.dump({'time':time.time(),'limits':{'seconds':60,'process_group_RSS_bytes':3*1024**3},'attempt':1,'model_budget':0,'pose_setters':0},f)
T=time.monotonic();active=None;reason=None;exception=None;peak=0;samples=0;code=None;cleanup=[]
def stop_signal(signum,frame):raise RuntimeError('Supervisor signal '+str(signum))
signal.signal(signal.SIGTERM,stop_signal);signal.signal(signal.SIGINT,stop_signal)
try:
 with log.open('x') as f:
  active=subprocess.Popen(request['blender_argv'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  while active.poll() is None:
   try:
    ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=parse_ps(ps.stdout);rss=sum(r[2]*1024 for r in rows if r[1]==active.pid)
    if rss>0:peak=max(peak,rss);samples+=1
    elif active.poll() is None:reason='RSS unavailable live own group'
   except (ValueError,subprocess.SubprocessError,OSError) as e:reason='RSS supervision unavailable '+repr(e)
   if time.monotonic()-T>60:reason='60second wall cap'
   if peak>3*1024**3:reason='3GiB process-group RSS cap'
   if reason:print('RESOURCE_STOP',reason,file=f,flush=True);break
   time.sleep(.25)
except BaseException as e:exception=traceback.format_exc();reason='supervisor exception '+repr(e)
finally:
 cleanup=stop_owned_group(active)
 if active is not None:code=active.wait()
 if log.exists():print(log.read_text(),flush=True)
 integrity['after']=hash_inputs(ROOT,allrefs)
 (RUN/'data/e0_input_integrity.json').write_text(json.dumps(integrity,indent=2))
 capture_path=RUN/'data/e0_capture.json';capture=json.loads(capture_path.read_text()) if capture_path.exists() else None
 passed=code==0 and reason is None and capture is not None and capture['capture_completed'] and not integrity['after']['mismatches']
 result={'exit_code':code,'resource_stop':reason,'exception':exception,'cleanup':cleanup,'seconds':time.monotonic()-T,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'interval_seconds':.25,'capture_completed':passed,'input_hashes_before_after_equal':not integrity['before']['mismatches'] and not integrity['after']['mismatches'],'continuous_error_proven':False,'retry':False}
 with (RUN/'data/e0_supervisor_result.json').open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result),flush=True)
raise SystemExit(0 if passed else 1)
