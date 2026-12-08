"""P52 bounded managed command entry; cooperative control, not an OS sandbox."""
from pathlib import Path
from datetime import datetime,timezone
import copy,hashlib,json,math,os,signal,subprocess,sys,time,uuid
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'tools'))
import journal_runtime as J
from blender_workflow_guard import command_hash
BASE=ROOT/'config/resource_runtime';CONTROL=ROOT/'config/blender_workflow_control.json'
BATCH=ROOT/'outputs/knowledge/blender_workflow/2026-10-10_2255_resource_entry_v09'
PROBE=BATCH/'scripts/tests/p52_probe_worker.py'
IDS={'P52_probe_H':'heavy','P52_probe_L1':'light','P52_probe_L2':'light'}
OWNER='01a1242b-5d4d-7003-8516-06c839552852';TRIAL='P52_RESOURCE_ENTRY_TRIAL'
CODE=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();METRICS=[]
class Rejected(Exception):pass
class Unknown(Exception):pass
def need(v,message):
 if not v:raise Rejected(message)
def finite(v):
 if type(v) is float:need(math.isfinite(v),'nonfinite number')
 elif type(v) is dict:
  for k,x in v.items():need(type(k) is str,'JSON key');finite(x)
 elif type(v) is list:
  for x in v:finite(x)
 elif v is not None:need(type(v) in (int,str,bool),'JSON type')
 return v
def payload(v,cap):
 raw=(json.dumps(finite(v),ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=cap,'encoded byte bound');return raw
def read(path,cap):
 start=time.monotonic()
 try:
  with path.open('rb') as f:
   a=os.fstat(f.fileno());raw=f.read(cap+1);z=os.fstat(f.fileno())
  need(len(raw)<=cap and (a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_size,z.st_mtime_ns,z.st_ctime_ns),'read size/stability')
  def reject(_):raise ValueError('nonfinite JSON')
  value=finite(json.loads(raw,parse_constant=reject));return value,hashlib.sha256(raw).hexdigest()
 except (OSError,ValueError,TypeError,Rejected,RecursionError) as e:raise Unknown('unreadable durable record: '+str(path)) from e
 finally:
  if path==CONTROL:METRICS.append({'control_read_s':time.monotonic()-start})
def put(path,v,cap=1048576):
 if path==BASE/'ledger.json':validate_ledger(v)
 payload(v,cap);J.atomic(path,v)
def sig(p):
 s=p.stat();return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def verify_binding_identities(bindings):
 # The input was already authorized and hashed. Losing that binding is Unknown,
 # even before Popen; it must not take the confirmed-cancellation branch.
 try:
  for path,expected in bindings:
   if sig(path)!=expected:raise Unknown('registered input identity changed before launch')
 except OSError as exc:raise Unknown('registered input stat unavailable before launch') from exc

def evidence(e):
 try:return _evidence(e)
 except (Rejected,OSError,ValueError,TypeError,KeyError) as exc:raise Unknown('registered evidence unavailable or changed') from exc
def _evidence(e):
 need(type(e) is dict and set(e)=={'path','sha256'},'evidence fields');need(type(e['path']) is str and type(e['sha256']) is str and len(e['sha256'])==64,'evidence values');p=(ROOT/e['path']).resolve();need(p.is_relative_to(ROOT) and p.is_file(),'evidence path');a=sig(p)
 with p.open('rb') as f:raw=f.read(4194305)
 need(len(raw)<=4194304 and sig(p)==a and hashlib.sha256(raw).hexdigest()==e['sha256'],'evidence changed');return p,a
def descendant(p,roots):
 need(type(roots) is list and bool(roots) and all(type(x) is str for x in roots),'allowed roots')
 return any(p.is_relative_to((ROOT/x).resolve()) and p!=(ROOT/x).resolve() for x in roots)
def authorize(command,log,task_id,timeout):
 d,digest=read(CONTROL,4194304)
 try:
  need(type(d) is dict and type(d.get('schema_version')) is int and d['schema_version']==1,'control schema');need(d.get('project_phase')=='user_paused' and d.get('user_pause',{}).get('active') is True,'production pause invariant')
  trial=d.get('bounded_trial');need(type(trial) is dict and trial.get('active') is True and trial.get('id')==TRIAL,'trial inactive');need(trial.get('allowed_task_ids')==list(IDS),'trial IDs')
  deadline=datetime.fromisoformat(trial['hard_stop_at']);need(deadline.tzinfo is not None and datetime.now(timezone.utc)<deadline<=datetime.fromisoformat('2026-10-11T06:20:11.910095+00:00'),'trial expired or exceeds activation bound');bindings=[evidence(trial['authorization_evidence']),evidence(trial['plan'])]
  need(task_id in IDS and type(d.get('tasks')) is dict,'managed task ID');t=d['tasks'].get(task_id);need(type(t) is dict,'registered managed task')
  required={'operation','role','thread_id','writes_model','scope_revision','commands_sha256','inputs','task_evidence','authorization_evidence','output_roots','log_roots','resource'};need(set(t)==required,'task fields')
  need(t['operation']=='runtime_probe' and t['role']=='technical' and t['thread_id']==OWNER and t['writes_model'] is False and t['scope_revision']==d.get('scope_revision'),'task role/scope')
  need(type(command) is list and command and all(type(x) is str and x for x in command),'argv');need(Path(command[0]).name.lower() not in ('blender','blender.exe'),'no Blender pilot');need(t['commands_sha256']==[command_hash(command)],'actual argv binding')
  need(type(t['inputs']) is list and 0<len(t['inputs'])<=8,'input bindings');bindings.extend(evidence(e) for e in t['inputs']);bindings.extend([evidence(t['task_evidence']),evidence(t['authorization_evidence'])]);need(t['authorization_evidence']==trial['authorization_evidence'] and t['task_evidence']==trial['plan'],'trial evidence linkage')
  bound={p for p,_ in bindings};need(PROBE in bound and all((ROOT/x).resolve() in bound for x in command[1:] if Path(x).suffix in ('.py','.blend')),'argv script inputs')
  need(all((ROOT/x).resolve().is_relative_to(BATCH/'logs/review') for x in t['log_roots']),'permitted log scope');need(all((ROOT/x).resolve().is_relative_to(BATCH/'data/review') for x in t['output_roots']),'permitted output scope');need(descendant(log.resolve(),t['log_roots']),'log root');need(any(str((ROOT/x).resolve()) in command for x in t['output_roots']),'output argv root binding')
  limits=t['resource'];need(type(limits) is dict and limits=={'kind':IDS[task_id],'queue_seconds':4,'worker_seconds':4,'total_seconds':10,'rss_bytes':536870912},'reviewed limits');need(type(timeout) is int and 1<=timeout<=10,'caller timeout')
  return t,digest,bindings,deadline
 except (KeyError,TypeError,ValueError,OSError) as e:raise Rejected('invalid managed authorization') from e
def validate_ledger(s):
 try:
  finite(s)
  need(type(s) is dict and set(s)=={'schema','backend_sha256','slots','operations'},'ledger fields');need(type(s['schema']) is int and s['schema']==1 and s['backend_sha256']==CODE,'stale backend binding');need(type(s['slots']) is dict and set(s['slots'])=={'H1','L1','L2'},'slots');need(type(s['operations']) is dict and len(s['operations'])<=16,'operation capacity')
  for op,r in s['operations'].items():
   need(type(op) is str and len(op)==32 and all(c in '0123456789abcdef' for c in op),'operation ID');need(type(r) is dict and set(r)=={'id','task','argv_sha256','kind','slot','status','pid','queued','started','control_sha256'},'operation fields');need(r['id']==op and r['task'] in IDS and r['kind']==IDS[r['task']],'operation identity');need(r['status'] in ('queued','reserved','running','stop_unconfirmed'),'operation status');need(type(r['queued']) in (int,float) and not isinstance(r['queued'],bool) and r['queued']>=0,'queued time');need(type(r['argv_sha256']) is str and len(r['argv_sha256'])==64 and type(r['control_sha256']) is str and len(r['control_sha256'])==64,'digests')
   sl=r['slot'];need(sl is None or (sl in s['slots'] and s['slots'][sl]==op and (sl=='H1')==(r['kind']=='heavy')),'slot binding');need((r['pid'] is None)==(r['started'] is None),'pid/start')
   if r['pid'] is not None:need(type(r['pid']) is int and r['pid']>0 and type(r['started']) in (int,float) and not isinstance(r['started'],bool) and r['started']>=0 and sl is not None,'running identity')
   if r['status']=='queued':need(sl is None and r['pid'] is None,'queued evidence')
   if r['status']=='reserved':need(sl is not None and r['pid'] is None,'reservation')
   if r['status']=='running':need(r['pid'] is not None,'running process')
  for sl,op in s['slots'].items():need(op is None or (type(op) is str and op in s['operations'] and s['operations'][op]['slot']==sl),'slot reciprocal')
  payload(s,1048576);return s
 except (Rejected,KeyError,TypeError,ValueError) as e:raise Unknown('invalid canonical ledger') from e
def load_ledger():
 s,_=read(BASE/'ledger.json',1048576);return validate_ledger(s)
def store_denied(store):
 p=store/'runtime_control.json'
 if p.exists():
  value,_=read(p,1048576)
  if type(value) is not dict or type(value.get('blocked')) is not bool:raise Unknown('invalid existing journal denial')
  if value['blocked']:return True
 return any((store/'stops').glob('*.active')) or any((store/'stops').glob('*.pending'))
def denied():return any((BASE/'denials').iterdir()) or any((BASE/'stopping').iterdir())
def initialize():
 BASE.mkdir(exist_ok=False);(BASE/'operations').mkdir();(BASE/'denials').mkdir();(BASE/'stopping').mkdir();put(BASE/'ledger.json',{'schema':1,'backend_sha256':CODE,'slots':{'H1':None,'L1':None,'L2':None},'operations':{}})
def unknown(op,reason,receipt):
 receipt.update(status='stop_unconfirmed',confirmed=False,reason=str(reason))
 try:
  raw=payload({'reason':str(reason),'receipt':receipt,'backend_sha256':CODE},1048576)
  with (BASE/'denials'/(op+'.json')).open('xb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
 except (OSError,Rejected):pass
 return 125,receipt
def sample(pgid):
 start=time.monotonic();p=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,stat=,rss='],capture_output=True,text=True,timeout=.20,check=True);rows=[]
 for line in p.stdout.splitlines():
  a=line.split();need(len(a)==5,'process table');pid,ppid,group=int(a[0]),int(a[1]),int(a[2]);rss=int(a[4]);need(rss>=0,'RSS')
  if group==pgid:rows.append({'pid':pid,'ppid':ppid,'pgid':group,'stat':a[3],'rss_bytes':rss*1024})
 elapsed=time.monotonic()-start;need(elapsed<=.20,'full process query');return rows,elapsed
def managed_rejection(command,log,task_id=None,blender_task=None):
 if task_id:return None
 scoped=bool(blender_task) or (command and Path(command[0]).name.lower() in ('blender','blender.exe') and any('mantis_lux' in str(v) for v in [*command,log]))
 if scoped:return 'scoped Blender requires explicit backend resource registration; old tasks stay paused'
 if any(str(PROBE)==str((ROOT/x).resolve()) for x in command[1:] if not x.startswith('-')):return 'registered probe requires --managed-task'
 return None
def pause_trial():
 op=uuid.uuid4().hex
 with J.transaction(BASE):
  d,before=read(CONTROL,4194304);need(type(d.get('bounded_trial')) is dict and d['bounded_trial'].get('id')==TRIAL,'P52 trial required');d['bounded_trial']['active']=False;raw=payload(d,4194304);J.atomic(CONTROL,d)
  receipt={'id':op,'kind':'pause_request','trial':TRIAL,'status':'request_committed','active':False,'group_exit_confirmed':False,'control_before_sha256':before,'control_after_sha256':hashlib.sha256(raw).hexdigest(),'committed_utc':datetime.now(timezone.utc).isoformat(),'backend_sha256':CODE,'gate':str(BASE/'journal.lock')};put(BASE/'operations'/(op+'.json'),receipt)
 return receipt
def execute(store,command,log,timeout,task_id,rejection=None,cwd=None):
 op=uuid.uuid4().hex;receipt={'id':op,'task_id':task_id,'command':command,'log':str(log),'backend_sha256':CODE,'status':'registered','confirmed':False,'pid':None,'pgid':None,'started':time.time(),'control_metrics':METRICS};proc=None;out=None;slot=None;registered=False;began=time.monotonic();peak=0;queries=[];refresh_times=[];last_refresh=None;stopfile=BASE/'stopping'/(op+'.json');code=125
 try:
  if rejection:raise Rejected(rejection)
  t,digest,bindings,deadline=authorize(command,log,task_id,timeout)
  log.parent.mkdir(parents=True,exist_ok=True)
  with J.transaction(BASE):
   s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');need(len(s['operations'])<16,'outstanding operation limit');need(not log.exists(),'exclusive log already exists');s['operations'][op]={'id':op,'task':task_id,'argv_sha256':command_hash(command),'kind':t['resource']['kind'],'slot':None,'status':'queued','pid':None,'queued':began,'started':None,'control_sha256':digest};put(BASE/'ledger.json',s);registered=True
  while slot is None:
   if time.monotonic()-began>=4:raise Rejected('queue timeout')
   t,digest,bindings,deadline=authorize(command,log,task_id,timeout)
   with J.transaction(BASE):
    s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');choices=['H1'] if t['resource']['kind']=='heavy' else ['L1','L2'];slot=next((k for k in choices if s['slots'][k] is None),None)
    if slot is not None:
     s['slots'][slot]=op;s['operations'][op].update(slot=slot,status='reserved',control_sha256=digest);put(BASE/'ledger.json',s)
   if slot is None:time.sleep(.025)
  with J.transaction(BASE):
   s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');_,actual_digest=read(CONTROL,4194304);need(actual_digest==digest,'control changed at launch');need(datetime.now(timezone.utc)<deadline,'trial expired at launch');verify_binding_identities(bindings)
   out=log.open('x');proc=subprocess.Popen(command,cwd=cwd or ROOT,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});launched=time.monotonic();s['operations'][op].update(status='running',pid=proc.pid,started=launched);put(BASE/'ledger.json',s);receipt.update(status='running',pid=proc.pid,pgid=proc.pid,control_sha256=digest)
  while True:
   refreshed=time.monotonic()
   if last_refresh is not None:
    refresh_times.append(refreshed-last_refresh);need(refresh_times[-1]<=.10,'whole refresh interval')
   last_refresh=refreshed
   authorize(command,log,task_id,timeout)
   rows,q=sample(proc.pid);queries.append(q);peak=max(peak,sum(r['rss_bytes'] for r in rows));need(len(rows)<=6 and peak<=536870912,'owned resource bound');need(log.stat().st_size<=1048576,'log bound')
   if proc.poll() is not None:
    rows,q=sample(proc.pid);queries.append(q)
    need(not rows,'leader exited with remaining group');need(proc.returncode==0,'nonzero worker return code');code=0;receipt.update(status='completed',confirmed=True,exitcode=0);break
   if time.monotonic()-launched>=4 or time.monotonic()-began>=min(timeout,10):raise Rejected('runtime bound')
   time.sleep(.025)
 except BaseException as exc:
  quiescent=False;cleanup=None
  if not registered and isinstance(exc,Rejected):receipt.update(status='rejected',reason=str(exc),exitcode=3,confirmed=True);code=3
  else:
   try:
    put(stopfile,{'id':op,'reason':repr(exc)})
    with J.transaction(BASE):load_ledger();quiescent=True
   except BaseException:pass
   if proc is not None:
    try:cleanup=J.stop_group(proc)
    except BaseException as e:cleanup={'confirmed':False,'error':repr(e)}
   exited=proc is None or cleanup.get('confirmed') is True
   receipt.update(reason=repr(exc),cleanup=cleanup,exitcode=None if proc is None else proc.poll())
   if quiescent and exited and not isinstance(exc,(Unknown,TimeoutError)):
    receipt.update(status='cancelled',confirmed=True);code=3
   else:code,receipt=unknown(op,exc,receipt)
 finally:
  if out:out.flush();out.close()
  if registered:
   try:
    with J.transaction(BASE):
     s=load_ledger()
     if receipt['confirmed']:
      rec=s['operations'].pop(op)
      if rec['slot'] is not None:s['slots'][rec['slot']]=None
     else:s['operations'][op]['status']='stop_unconfirmed'
     put(BASE/'ledger.json',s)
    if receipt['confirmed'] and stopfile.exists():stopfile.unlink()
   except BaseException as exc:code,receipt=unknown(op,exc,receipt)
  receipt.update(finished=time.time(),elapsed_s=time.monotonic()-began,sampled_peak_group_rss_bytes=peak,query_times=queries,refresh_intervals=refresh_times,metadata_locks=list(J.LOCK_METRICS));receipt['exit_code']=code
  try:
   (store/'operations').mkdir(parents=True,exist_ok=True);put(store/'operations'/(op+'.json'),receipt);put(BASE/'operations'/(op+'.json'),receipt)
  except BaseException as exc:code,receipt=unknown(op,exc,receipt)
 return code,receipt
