"""One-shot production supervisor. NEVER run/import during preparation."""
import time
START=time.monotonic()
import sys,os,json,hashlib,subprocess,selectors,traceback,secrets
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import runtime_support as U
from execution_support import Observer
from math_core import Stop
from lifecycle import persist_marker,failure_closure
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());VERSION=Path(__file__).resolve().parents[1];RUN=VERSION.parent
def limited_json(p,cap=1048576):
 if p.stat().st_size>cap:raise Stop('INPUT_CHANGED',{'oversize_control':str(p)})
 raw=p.read_bytes();return json.loads(raw),hashlib.sha256(raw).hexdigest()
def main():
 # Exclusive creation permanently consumes the numerical attempt, including malformed/partial marker.
 marker_path=RUN/'data/production_attempt_started.json'
 try:marker=marker_path.open('xb',buffering=0)
 except FileExistsError:
  print('STOP: permanent attempt marker exists; no retry',flush=True);return 9
 observer=None;worker=None;failure=None;req=None;limits=None;out=RUN/'data/production';before=[];after=[];proofs=[];actions=[];result=None;worker_exit=None;terminal=None;refs=[];failure_audit=None;secondary_failures=[]
 try:
  persist_marker(marker,b'{"attempt_consumed":true,"initializing":true}\n')
  provisional,_=limited_json(RUN/'data/parameters.json');limits=provisional['limits']
  out.mkdir(exist_ok=False)
  observer=Observer(RUN,limits,os.getppid(),START,out/'resources.jsonl');observer.start_thread()
  req,rsha=limited_json(VERSION/'data/registration_request.json',4*1024*1024)
  auth,asha=limited_json(VERSION/'data/p_execution_authorization.json')
  if auth.get('authorized') is not True or auth.get('task_id')!=req['task_id'] or auth.get('registration_sha256')!=rsha:raise Stop('UNAUTHORIZED',{'kind':'P one-shot authorization absent or mismatched'})
  state,_=limited_json(ROOT/'config/blender_workflow_control.json',8*1024*1024)
  if state['tasks'].get(req['task_id'])!=req['task']:raise Stop('UNAUTHORIZED',{'kind':'registered task differs'})
  params=U.load_bound_json(ROOT,req['parameters'],1048576)
  if params!=provisional:raise Stop('INPUT_CHANGED',{'parameters':'provisional and registered differ'})
  if str(Path(sys.executable).resolve())!=req['runtime_executable'] or sys.version!=req['runtime_version']:raise Stop('INPUT_CHANGED',{'runtime':'executable/version'})
  nonce=secrets.token_hex(32)
  body=U.encode({'attempt_consumed':True,'attempt':1,'task_id':req['task_id'],'registration_sha256':rsha,'authorization_sha256':asha,'supervisor_pid':os.getpid(),'journal_pid':os.getppid(),'launch_nonce':nonce,'no_retry':True},1048576)
  marker_sha=persist_marker(marker,body);marker.close()
  refs=req['project_inputs']+req['implementation_inputs']+req['runtime_inputs']
  before=U.hash_bindings(ROOT,refs,observer.check)
  # Bind controls again after initial hashing and before worker spawn.
  if limited_json(VERSION/'data/registration_request.json',4*1024*1024)[1]!=rsha or limited_json(VERSION/'data/p_execution_authorization.json')[1]!=asha:raise Stop('INPUT_CHANGED',{'control':'changed before worker'})
  env=os.environ.copy();env['B54_LAUNCH_NONCE']=nonce;env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONHASHSEED']='0'
  spawn=time.monotonic()
  worker=subprocess.Popen(req['worker_argv'],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
  observer.worker=worker;selector=selectors.DefaultSelector();selector.register(worker.stdout,selectors.EVENT_READ);stdout_bytes=0
  with (out/'worker_stdout.log').open('xb',buffering=0) as log:
   while worker.poll() is None:
    observer.check()
    if time.monotonic()-spawn>limits['worker_seconds']:raise Stop('RESOURCE_STOP',{'worker_wall':'parent local spawn clock'})
    for key,mask in selector.select(.02):
     data=os.read(key.fd,4096)
     if data:
      stdout_bytes+=len(data)
      if stdout_bytes>limits['stdout_bytes']:raise Stop('RESOURCE_STOP',{'worker_stdout':stdout_bytes})
      log.write(data)
     else:selector.unregister(key.fileobj)
   while selector.get_map():
    observer.check()
    events=selector.select(.02)
    if not events:raise Stop('EXECUTION_FAULT',{'worker_stdout':'pipe still open after leader exit'})
    for key,mask in events:
     data=os.read(key.fd,4096)
     if not data:selector.unregister(key.fileobj);continue
     stdout_bytes+=len(data)
     if stdout_bytes>limits['stdout_bytes']:raise Stop('RESOURCE_STOP',{'worker_stdout':stdout_bytes})
     log.write(data)
   os.fsync(log.fileno())
  selector.close();worker.stdout.close();worker_exit=worker.wait(timeout=.1)
  if time.monotonic()-spawn>limits['worker_seconds']:raise Stop('RESOURCE_STOP',{'worker_wall':'startup through actual exit exceeds bound'})
  observer.check();observed=observer.final_sample
  # Force no process-group survivors. Normal worker must be wholly gone, not merely its leader.
  try:os.killpg(worker.pid,0)
  except ProcessLookupError:pass
  else:raise Stop('EXECUTION_FAULT',{'worker':'process group survives leader exit'})
  result,rhash=limited_json(out/'worker_result.json');finished,_=limited_json(out/'worker_finished.json')
  if finished.get('result_sha256')!=rhash or not finished.get('success') or not finished.get('within_deadline'):raise Stop('WORKER_STOPPED',{'finished':finished,'worker_failure':result.get('failure')})
  if result.get('completed_stages')!=params['stages']:raise Stop('UNPROVED',{'stages':'missing or reordered'})
  names=result.get('proof_files',[])
  if len(names)>limits['max_shards'] or len(names)!=len(set(names)):raise Stop('UNPROVED',{'proofs':'duplicate/too many'})
  expected=[str((out/f'proof_{i:03d}.jsonl').relative_to(ROOT)) for i in range(len(names))]
  if names!=expected or not names:raise Stop('UNPROVED',{'proofs':'nonsequential/empty'})
  if sorted(p.name for p in out.glob('proof_*.jsonl'))!=[Path(p).name for p in names]:raise Stop('UNPROVED',{'proofs':'undeclared shards'})
  for name in names:proofs.append({'path':name,'sha256':U.hash_file(ROOT/name,observer.check,limits['file_bytes'])})
  after=U.hash_bindings(ROOT,refs,observer.check)
  if limited_json(VERSION/'data/registration_request.json',4*1024*1024)[1]!=rsha or limited_json(VERSION/'data/p_execution_authorization.json')[1]!=asha:raise Stop('INPUT_CHANGED',{'control':'changed during run'})
  if U.hash_file(marker_path,observer.check)!=marker_sha:raise Stop('INPUT_CHANGED',{'marker':'changed'})
  final_config,_=limited_json(ROOT/'config/blender_workflow_control.json',8*1024*1024)
  if final_config['tasks'].get(req['task_id'])!=req['task']:raise Stop('INPUT_CHANGED',{'task':'changed during run'})
  if not U.final_gate(result,worker_exit,True,True,time.monotonic()-START,limits['supervisor_seconds'],True):raise Stop('FINAL_GATE_FAILURE',{'worker_exit':worker_exit,'worker_status':result.get('status')})
 except BaseException as e:
  failure={'kind':e.kind,'detail':e.detail} if isinstance(e,Stop) else {'kind':'EXECUTION_FAULT','detail':repr(e),'traceback':traceback.format_exc(limit=10)}
 finally:
  if not marker.closed:marker.close()
  try:actions=U.cleanup(worker)
  except BaseException as e:
   secondary_failures.append({'kind':'CLEANUP_FAILURE','detail':repr(e)})
   failure=failure or secondary_failures[-1]
  if observer:
   try:observer.check()
   except BaseException as e:failure=failure or {'kind':'OBSERVATION_FAILURE','detail':repr(e)}
  if failure is not None and limits is not None and req is not None:
   # No geometry retry: finite postmortem source/code/runtime hashes and already-written proof prefixes.
   refs=req['project_inputs']+req['implementation_inputs']+req['runtime_inputs']
   def forensic_check():
    if time.monotonic()-START>limits['supervisor_seconds']-2:raise Stop('RESOURCE_STOP',{'failure_audit':'remaining time reserved for final close'})
    if observer:observer.check()
    else:raise Stop('OBSERVATION_FAILURE',{'failure_audit':'observer unavailable'})
   try:
    failure_audit=failure_closure(ROOT,out,refs,limits,forensic_check)
    after=failure_audit['inputs_after'];proofs=failure_audit['closed_proof_hashes']
   except BaseException as e:failure_audit={'status':'unverified','reason':repr(e),'no_geometry_computation':True}
  if limits:
   try:
    out.mkdir(exist_ok=True)
    terminal={'status':'QUALIFIED_TARGET_FROZEN' if failure is None else 'STOPPED','attempt_consumed':True,'retry_allowed':False,'failure':failure,'worker_exit':worker_exit,'worker_result':result,'inputs_before':before,'inputs_after':after,'closed_proof_hashes':proofs,'cleanup':actions,'secondary_failures':secondary_failures,'failure_path_audit':failure_audit,'elapsed_before_report':time.monotonic()-START,'observer':{'samples':observer.samples,'peak_sampled_tree_RSS':observer.peak,'max_start_gap':observer.max_gap,'limitation':'sampling gaps cannot establish unobserved peaks; no OS memory hard clamp'} if observer else None}
    # Detailed input rows are a separate bounded record, not silently discarded.
    digest=U.write_exclusive(out/'supervisor_result.json',terminal,limits,RUN,True)
    if observer:observer.check();observer.stop();observer.sample()
    elapsed=time.monotonic()-START
    if elapsed>limits['supervisor_seconds']:raise Stop('RESOURCE_STOP',{'final_close_elapsed':elapsed})
    seal={'status':terminal['status'],'supervisor_result_sha256':digest,'elapsed_after_report_close':elapsed,'resource_log_sha256':U.hash_file(out/'resources.jsonl') if observer else None,'failure':failure,'all_close_hash_and_cleanup_gates':failure is None}
    U.write_exclusive(out/'final_seal.json',seal,limits,RUN,True)
    # Final actual close and full directory capacity checked, still on the original clock.
    if observer:observer.sample(record=False)
    U.inspect_tree(RUN,limits,True)
    if time.monotonic()-START>limits['supervisor_seconds']:raise Stop('RESOURCE_STOP',{'final_seal_close':'late'})
   except BaseException as e:
    failure=failure or {'kind':'TERMINAL_FAILURE','detail':repr(e)}
    if observer:
     observer.done.set()
     if observer.thread:observer.thread.join(.7)
    # Persistent late-stop sentinel always invalidates any earlier success-labelled report/seal.
    try:U.write_exclusive(out/'terminal_failure.json',{'failure':failure,'elapsed':time.monotonic()-START},limits,RUN,True)
    except BaseException:pass
  print(json.dumps({'status':'STOPPED' if failure else 'QUALIFIED_TARGET_FROZEN','attempt_consumed':True,'elapsed_after_all_closes':time.monotonic()-START,'failure':failure},default=str),flush=True)
 return 0 if failure is None and limits is not None and time.monotonic()-START<=limits['supervisor_seconds'] else 2
if __name__=='__main__':raise SystemExit(main())
