"""P52 bounded managed command entry; cooperative control, not an OS sandbox."""
from pathlib import Path
from datetime import datetime,timezone
import copy,hashlib,json,math,os,signal,subprocess,sys,time,uuid
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'tools'))
import journal_runtime as J
from blender_workflow_guard import command_hash,ROLES,MODEL_WRITES,PHASES
BASE=ROOT/'config/resource_runtime';CONTROL=ROOT/'config/blender_workflow_control.json'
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

def evidence(e,max_bytes=4194304):
 try:
  need(type(e) is dict and set(e)=={'path','sha256'},'evidence fields');need(type(e['path']) is str and type(e['sha256']) is str and len(e['sha256'])==64,'evidence values');p=(ROOT/e['path']).resolve();need(p.is_relative_to(ROOT) and p.is_file(),'evidence path');a=sig(p);need(a[2]<=max_bytes,'declared asset byte bound');h=hashlib.sha256();size=0
  with p.open('rb') as f:
   while True:
    block=f.read(1048576)
    if not block:break
    size+=len(block);need(size<=max_bytes,'stream asset byte bound');h.update(block)
  need(size==a[2] and sig(p)==a and h.hexdigest()==e['sha256'],'evidence changed');return p,a
 except (Rejected,OSError,ValueError,TypeError,KeyError) as exc:raise Unknown('registered evidence unavailable or changed') from exc

def descendant(p,roots):
 need(type(roots) is list and bool(roots) and all(type(x) is str and x for x in roots),'allowed roots')
 resolved=[(ROOT/x).resolve() for x in roots];need(all(x.is_relative_to(ROOT) and x!=ROOT for x in resolved),'project-scoped roots')
 return any(p.is_relative_to(x) and p!=x for x in resolved)
def limits_of(t):
 r=t.get('resource');need(type(r) is dict and set(r)=={'kind','queue_seconds','worker_seconds','total_seconds','rss_bytes','max_asset_bytes'},'explicit resource limits');finite(r);need(r['kind'] in ('heavy','light'),'resource class')
 for k,cap in [('queue_seconds',300),('worker_seconds',3600),('total_seconds',7200)]:need(type(r[k]) in (int,float) and 0<r[k]<=cap,'positive reviewed time limit')
 need(r['total_seconds']>=r['queue_seconds']+r['worker_seconds'],'total covers queue and worker');need(type(r['rss_bytes']) is int and 1048576<=r['rss_bytes']<=34359738368,'RSS bound');need(type(r['max_asset_bytes']) is int and 1<=r['max_asset_bytes']<=17179869184,'asset bound');return r

def authorize(command,log,task_id,timeout,cache=None):
 d,digest=read(CONTROL,4194304)
 try:
  need(type(d) is dict and type(d.get('schema_version')) is int and d['schema_version']==1,'control schema');need(d.get('project_phase')!='user_paused' and d.get('user_pause',{}).get('active') is False,'global pause')
  trial=d.get('bounded_trial');need(type(trial) is dict and trial.get('active') is True and trial.get('paused',False) is False and type(trial.get('id')) is str and bool(trial['id']),'trial inactive');allow=trial.get('allowed_task_ids');need(type(allow) is list and 0<len(allow)<=16 and all(type(x) is str and x for x in allow) and len(set(allow))==len(allow) and task_id in allow,'current exact allowlist')
  deadline=datetime.fromisoformat(trial['hard_stop_at']);need(deadline.tzinfo is not None and datetime.now(timezone.utc)<deadline,'trial expired');need(type(d.get('tasks')) is dict and type(task_id) is str,'task registry');t=d['tasks'].get(task_id);need(type(t) is dict,'registered task');limits=limits_of(t)
  selected_role=t.get('role');selected_thread=t.get('thread_id');role_members={'A':[d.get('A_thread')],'P':[d.get('P_thread')],'B':d.get('B_threads',[]),'C':[d.get('C_thread')]}
  related=[t,trial,d.get('authorization'),d.get('scope_revision'),d.get('project_phase'),selected_thread in role_members.get(selected_role,[]),d.get('planner_required'),d.get('require_concept_reference')]
  if t.get('operation') in MODEL_WRITES or t.get('operation')=='export':
   related += [d.get('P_thread') if d.get('planner_required') else None,d.get('planning_assignments',{}).get(t.get('planning_assignment_id')),d.get('mother_scene_writer') if t.get('write_scope')=='mother_scene' else None,t.get('design_contract') in d.get('approved_design_briefs',[]),t.get('planning_contract') in d.get('approved_planning_contracts',[]),[x in d.get('approved_design_references',[]) for x in t.get('design_references',[])]]
  related_key=hashlib.sha256(json.dumps(related,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  if cache is not None and 'related_key' in cache and cache['related_key']!=related_key:raise Unknown('selected role/plan/design/authorization changed')

  operation=t.get('operation');role=t.get('role');thread=t.get('thread_id');registered={'A':[d.get('A_thread')],'P':[d.get('P_thread')],'B':d.get('B_threads',[]),'C':[d.get('C_thread')]};need(role in ROLES.get(operation,set()) and type(thread) is str and thread and thread in registered.get(role,[]),'current operation role');need(t.get('scope_revision')==d.get('scope_revision'),'current scope')
  phase=d.get('project_phase');need((operation=='inspect' and phase in {'proposal',*PHASES}) or operation in PHASES.get(phase,set()),'operation phase')
  if operation in MODEL_WRITES:
   need(t.get('writes_model') is True and t.get('write_scope') in ('isolated_module','mother_scene'),'model write scope')
   if operation in ('blockout','assembly'):need(t['write_scope']=='mother_scene','assembly writer scope')
   if t['write_scope']=='mother_scene':need(thread==d.get('mother_scene_writer'),'sole mother writer')
  else:need(t.get('writes_model') is False,'non-model operation')
  auth=d.get('authorization');need(type(auth) is dict and auth.get('id') and t.get('authorization_id')==auth['id'] and auth.get('scope_revision')==d.get('scope_revision') and auth.get('kind') in ('confirmed_design','explicit_direct_modeling') and auth.get('user_quote') and auth.get('source'),'current authorization')
  need(type(command) is list and command and all(type(x) is str and x for x in command),'argv');need(command_hash(command) in t.get('commands_sha256',[]),'actual argv binding');need(type(timeout) is int and 1<=timeout<=7200,'caller timeout');need(descendant(log.resolve(),t.get('log_roots')),'log root');descendant(log.resolve(),t.get('output_roots'))
  declarations=[trial['authorization_evidence'],trial['plan'],auth['evidence'],t['task_evidence']]
  if auth['kind']=='confirmed_design':declarations.append(auth['design'])
  inputs=t.get('inputs');need(type(inputs) is list and 0<len(inputs)<=128,'input bindings');declarations+=inputs
  if operation in MODEL_WRITES or operation=='export':
   design=t.get('design_contract');need(design in d.get('approved_design_briefs',[]),'approved design');declarations.append(design);need(type(t.get('visual_acceptance')) is list and t['visual_acceptance'] and all(type(x) is str and x.strip() for x in t['visual_acceptance']),'visual acceptance')
   if auth['kind']=='confirmed_design' or d.get('require_concept_reference'):
    refs=t.get('design_references');need(type(refs) is list and refs and all(x in d.get('approved_design_references',[]) for x in refs),'approved references');declarations+=refs
    if d.get('require_concept_reference'):need(any(Path(x['path']).suffix.lower() in ('.png','.jpg','.jpeg','.webp') for x in refs),'concept image')
   if d.get('planner_required'):
    assignment=d.get('planning_assignments',{}).get(t.get('planning_assignment_id'));need(type(assignment) is dict and assignment.get('status')=='released' and assignment.get('planner_thread_id')==d.get('P_thread') and assignment.get('B_thread_id')==thread,'released P assignment');need(assignment.get('project_phase')==phase and operation in assignment.get('operations',[]) and assignment.get('write_scope')==t.get('write_scope'),'assignment scope');contract=t.get('planning_contract');need(contract==assignment.get('planning_contract') and contract in d.get('approved_planning_contracts',[]) and assignment.get('design_contract')==design and assignment.get('module_ids') and assignment.get('output_root'),'plan bindings');declarations.append(contract)
  bound={(ROOT/e['path']).resolve() for e in inputs};need(Path(__file__).resolve() in bound and ROOT/'tools/project_journal.py' in bound,'frozen entry sources');need(any((ROOT/e['path']).resolve()==Path(__file__).resolve() and e['sha256']==CODE for e in inputs),'frozen backend code');need(all((ROOT/x).resolve() in bound for x in command[1:] if Path(x).suffix.lower() in ('.py','.blend')),'argv asset/script inputs')
  declaration_key=hashlib.sha256(json.dumps([t,trial,auth],sort_keys=True,separators=(',',':')).encode()).hexdigest()
  if cache is not None and 'bindings' in cache:
   if cache['declaration_key']!=declaration_key:raise Unknown('registered task/authorization changed')
   bindings=cache['bindings'];verify_binding_identities(bindings)
  else:
   unique={}
   for e in declarations:
    key=str((ROOT/e['path']).resolve())
    if key in unique and unique[key]!=e:raise Unknown('conflicting evidence binding')
    unique[key]=e
   bindings=[evidence(e,limits['max_asset_bytes']) for e in unique.values()]
   if cache is not None:cache.update(related_key=related_key,declaration_key=declaration_key,bindings=bindings,hashed_asset_bytes=sum(a[2] for _,a in bindings),asset_hash_passes=1)
  return t,digest,bindings,deadline
 except (KeyError,TypeError,ValueError,OSError) as e:raise Unknown('invalid registered authorization structure') from e

def validate_ledger(s):
 try:
  finite(s)
  need(type(s) is dict and set(s)=={'schema','backend_sha256','slots','operations'},'ledger fields');need(type(s['schema']) is int and s['schema']==1 and s['backend_sha256']==CODE,'stale backend binding');need(type(s['slots']) is dict and set(s['slots'])=={'H1','L1','L2'},'slots');need(type(s['operations']) is dict and len(s['operations'])<=16,'operation capacity')
  for op,r in s['operations'].items():
   need(type(op) is str and len(op)==32 and all(c in '0123456789abcdef' for c in op),'operation ID');need(type(r) is dict and set(r)=={'id','task','argv_sha256','kind','slot','status','pid','queued','started','control_sha256'},'operation fields');need(r['id']==op and type(r['task']) is str and bool(r['task']) and r['kind'] in ('heavy','light'),'operation identity');need(r['status'] in ('queued','reserved','running','stop_unconfirmed'),'operation status');need(type(r['queued']) in (int,float) and not isinstance(r['queued'],bool) and r['queued']>=0,'queued time');need(type(r['argv_sha256']) is str and len(r['argv_sha256'])==64 and type(r['control_sha256']) is str and len(r['control_sha256'])==64,'digests')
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
 scoped=bool(blender_task) or (command and Path(command[0]).name.lower() in ('blender','blender.exe'))
 if scoped:return 'Blender requires explicit current resource task registration'
 # Already registered command hashes cannot use the ordinary untagged route.
 try:
  d,_=read(CONTROL,4194304)
  if any(command_hash(command) in t.get('commands_sha256',[]) and 'resource' in t for t in d.get('tasks',{}).values()):return 'registered resource command requires task identification'
 except Unknown:return 'resource control unavailable'
 return None
def pause_trial():
 op=uuid.uuid4().hex
 with J.transaction(BASE):
  d,before=read(CONTROL,4194304);need(type(d.get('bounded_trial')) is dict and type(d['bounded_trial'].get('id')) is str,'current trial required');trial_id=d['bounded_trial']['id'];d['bounded_trial']['active']=False;raw=payload(d,4194304);J.atomic(CONTROL,d)
  receipt={'id':op,'kind':'pause_request','trial':trial_id,'status':'request_committed','active':False,'group_exit_confirmed':False,'control_before_sha256':before,'control_after_sha256':hashlib.sha256(raw).hexdigest(),'committed_utc':datetime.now(timezone.utc).isoformat(),'backend_sha256':CODE,'gate':str(BASE/'journal.lock')};put(BASE/'operations'/(op+'.json'),receipt)
 return receipt
def execute(store,command,log,timeout,task_id,rejection=None,cwd=None):
 op=uuid.uuid4().hex;receipt={'id':op,'task_id':task_id,'command':command,'log':str(log),'backend_sha256':CODE,'status':'registered','confirmed':False,'pid':None,'pgid':None,'started':time.time(),'control_metrics':METRICS};cache={};proc=None;out=None;slot=None;registered=False;began=time.monotonic();peak=0;queries=[];refresh_times=[];last_refresh=None;stopfile=BASE/'stopping'/(op+'.json');code=125
 try:
  if rejection:raise Rejected(rejection)
  t,digest,bindings,deadline=authorize(command,log,task_id,timeout,cache)
  log.parent.mkdir(parents=True,exist_ok=True)
  with J.transaction(BASE):
   s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');need(len(s['operations'])<16,'outstanding operation limit');need(not log.exists(),'exclusive log already exists');s['operations'][op]={'id':op,'task':task_id,'argv_sha256':command_hash(command),'kind':t['resource']['kind'],'slot':None,'status':'queued','pid':None,'queued':began,'started':None,'control_sha256':digest};put(BASE/'ledger.json',s);registered=True;queued=time.monotonic();limits=t['resource']
  while slot is None:
   if time.monotonic()-queued>=limits['queue_seconds'] or time.monotonic()-began>=min(timeout,limits['total_seconds']):raise Rejected('queue/total timeout')
   t,digest,bindings,deadline=authorize(command,log,task_id,timeout,cache)
   with J.transaction(BASE):
    s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');choices=['H1'] if t['resource']['kind']=='heavy' else ['L1','L2'];slot=next((k for k in choices if s['slots'][k] is None),None)
    if slot is not None:
     s['slots'][slot]=op;s['operations'][op].update(slot=slot,status='reserved',control_sha256=digest);put(BASE/'ledger.json',s)
   if slot is None:time.sleep(.025)
  with J.transaction(BASE):
   s=load_ledger();need(not denied() and not store_denied(store),'canonical or journal admission denied');_,actual_digest=read(CONTROL,4194304);need(actual_digest==digest,'control changed at launch');need(datetime.now(timezone.utc)<deadline,'trial expired at launch');need(time.monotonic()-began<min(timeout,limits['total_seconds']),'total timeout at launch');verify_binding_identities(bindings)
   out=log.open('x');proc=subprocess.Popen(command,cwd=cwd or ROOT,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});launched=time.monotonic();s['operations'][op].update(status='running',pid=proc.pid,started=launched);put(BASE/'ledger.json',s);receipt.update(status='running',pid=proc.pid,pgid=proc.pid,control_sha256=digest)
  while True:
   refreshed=time.monotonic()
   if last_refresh is not None:
    refresh_times.append(refreshed-last_refresh);need(refresh_times[-1]<=.10,'whole refresh interval')
   last_refresh=refreshed
   authorize(command,log,task_id,timeout,cache)
   rows,q=sample(proc.pid);queries.append(q);peak=max(peak,sum(r['rss_bytes'] for r in rows));need(len(rows)<=6 and peak<=limits['rss_bytes'],'owned resource bound');need(log.stat().st_size<=1048576,'log bound')
   if proc.poll() is not None:
    rows,q=sample(proc.pid);queries.append(q)
    need(not rows,'leader exited with remaining group');need(proc.returncode==0,'nonzero worker return code');code=0;receipt.update(status='completed',confirmed=True,exitcode=0);break
   if time.monotonic()-launched>=limits['worker_seconds'] or time.monotonic()-began>=min(timeout,limits['total_seconds']):raise Rejected('runtime bound')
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
  receipt.update(finished=time.time(),elapsed_s=time.monotonic()-began,sampled_peak_group_rss_bytes=peak,asset_binding={'hash_passes':cache.get('asset_hash_passes',0),'hashed_bytes':cache.get('hashed_asset_bytes',0)},query_times=queries,refresh_intervals=refresh_times,metadata_locks=list(J.LOCK_METRICS));receipt['exit_code']=code
  try:
   (store/'operations').mkdir(parents=True,exist_ok=True);put(store/'operations'/(op+'.json'),receipt);put(BASE/'operations'/(op+'.json'),receipt)
  except BaseException as exc:code,receipt=unknown(op,exc,receipt)
 return code,receipt
