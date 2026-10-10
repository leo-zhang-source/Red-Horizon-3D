"""P-registered journal-wrapped launcher. Explicit guard for inner Blender argv."""
from pathlib import Path
import sys,json,hashlib,subprocess,time,os,signal
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import preflight,command_hash
request=json.loads((RUN/'data/registration_pose.json').read_text());cmd=request['blender_argv'];log=RUN/'logs/04_actual_blender_pose.log'
for q in request['task']['inputs']:
 h=hashlib.sha256()
 with (ROOT/q['path']).open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 assert h.hexdigest()==q['sha256'],q['path']
registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']]
assert registered==request['task'],'P registry differs from frozen request'
assert command_hash(request['argv']) in registered['commands_sha256'],'Outer launcher not registered'
reason=preflight(ROOT,cmd,log,request['task_id']);assert reason is None,reason
with (RUN/'data/supervisor_started.json').open('x') as f:json.dump({'time':time.time(),'candidate':request['candidate'],'method_attempt':1,'model_budget':0,'limits':{'seconds':300,'RSS_bytes':3*1024**3}},f)
T=time.monotonic();peak=0;samples=0;reason=None;proc=None
with log.open('x') as f:
 proc=subprocess.Popen(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 while proc.poll() is None:
  try:
   ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True)
   rows=[tuple(map(int,line.split())) for line in ps.stdout.splitlines() if line.strip()];rss=sum(r[2]*1024 for r in rows if r[1]==proc.pid)
   if rss>0:peak=max(peak,rss);samples+=1
   elif proc.poll() is None:reason='live process group RSS unavailable'
  except (ValueError,subprocess.SubprocessError):reason='RSS supervision unavailable'
  if time.monotonic()-T>300:reason='300 second wall cap'
  if peak>3*1024**3:reason='3GiB process group RSS cap'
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
# Forward retained Blender output so outer journal also captures errors.
print(log.read_text(),flush=True)
result_path=RUN/'data/pose_result.json';result=json.loads(result_path.read_text()) if result_path.exists() else None
out={'exit_code':code,'resource_stop':reason,'seconds':time.monotonic()-T,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'interval_seconds':.25,'termination_grace_seconds':3,'result_written':result is not None,'passed':code==0 and reason is None and result is not None and result['passed'],'guard':'Explicit unmodified project guard checked exact inner Blender argv before launch; outer invocation through journal; both commands registered','retry':False}
with (RUN/'data/supervisor_result.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps(out),flush=True)
raise SystemExit(0 if out['passed'] else 1)
