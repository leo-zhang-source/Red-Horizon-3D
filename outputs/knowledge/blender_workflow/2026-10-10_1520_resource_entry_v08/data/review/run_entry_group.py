"""Independent P51 actual installed CLI checks; no candidate implementation import."""
from pathlib import Path
import argparse, copy, datetime, fcntl, hashlib, json, os, signal, subprocess, sys, threading, time, traceback

B=Path(__file__).resolve().parents[2]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'tools'))
import journal_runtime as J
p=argparse.ArgumentParser();p.add_argument('--group',type=int,required=True);p.add_argument('--version',required=True);p.add_argument('--freeze',type=Path,required=True);p.add_argument('--lease',required=True);a=p.parse_args()
D=B/'data/review'/('g'+str(a.group)+'_'+a.version);D.mkdir(exist_ok=False)
LOG=B/'logs/review';BASE=ROOT/'config/resource_runtime';CONTROL=ROOT/'config/blender_workflow_control.json';ENTRY=ROOT/'tools/project_journal.py'
load=lambda x:json.loads(x.read_text());sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
manifest=load(B/'data/author/probe_registration.json');freeze_record=load(a.freeze);frozen=freeze_record['source_hashes'];activation=load(B/'data/root/activation.json');baseline=load(B/'backups/blender_workflow_control.json');initial_control=CONTROL.read_bytes();start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();checks=[];evidence=[];children=[];samples=[];known=set();done=threading.Event();observer_error=[];failure=None;counter=0
def protected(s):
 s=copy.deepcopy(s);s.pop('bounded_trial',None)
 for name in manifest['tasks']:s['tasks'].pop(name,None)
 return s
def bound_hashes():
 return {'project_journal.py':sha(ENTRY),'resource_runtime.py':sha(ROOT/'tools/resource_runtime.py'),'p51_probe_worker.py':sha(B/'scripts/tests/p51_probe_worker.py')}
def ck(name,condition,detail=None):
 checks.append({'name':name,'passed':bool(condition),'detail':detail})
 if not condition:raise AssertionError(name)
def markers():
 out={}
 for path in (B/'data/review/probe_markers').rglob('*.ready.json'):
  try:
   v=load(path);out[v['leader']]=v
  except (OSError,ValueError,KeyError):pass
 return out
prior_markers=set(markers());before_hashes=bound_hashes()
def query():
 began=time.monotonic();out=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,stat=,rss='],capture_output=True,text=True,check=True,timeout=.20);rows=[]
 for line in out.stdout.splitlines():
  pid,ppid,pgid,stat,rss=line.split();rows.append({'pid':int(pid),'ppid':int(ppid),'pgid':int(pgid),'stat':stat,'rss_kib':int(rss)})
 elapsed=time.monotonic()-began
 if elapsed>.20:raise AssertionError('whole independent query exceeded.20')
 return rows,elapsed
observer_process_receipt={}
def observe():
 try:
  config=D/'observer_config.json';stop=D/'observer.stop';result=D/'observer_result.json';config.write_text(json.dumps({'markers':str(B/'data/review/probe_markers'),'base':str(BASE),'stop':str(stop),'result':str(result),'prior':list(prior_markers)}));proc=subprocess.Popen([sys.executable,'-B',str(B/'data/review/entry_observer.py'),str(config)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  while not done.is_set() and proc.poll() is None:time.sleep(.01)
  stop.write_text('stop after final coordinator cleanup')
  stdout,stderr=proc.communicate(timeout=.6);record=load(result);samples.extend(record['samples']);observer_process_receipt.update(pid=proc.pid,exitcode=proc.returncode,stdout=stdout,stderr=stderr,clock=record['clock'])
  if record['error']:observer_error.append(record['error'])
 except BaseException as e:observer_error.append(repr(e))
def wait(fn,seconds=2):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if observer_error:raise AssertionError(observer_error[-1])
  value=fn()
  if value:return value
  time.sleep(.01)
 raise TimeoutError('independent causal deadline')
def mutation(fn):
 with J.transaction(BASE):
  c=load(CONTROL);ck('control protected fields before mutation',protected(c)==protected(baseline));fn(c);ck('control protected fields after mutation',protected(c)==protected(baseline));J.atomic(CONTROL,c)
def active(value):mutation(lambda c:c['bounded_trial'].__setitem__('active',value))
def launch(task='P51_probe_H',argv=None,log=None,managed=True,extra=None,store=None,timeout=3):
 global counter
 counter+=1;log=log or LOG/(f'g{a.group}_{a.version}_{counter:02d}.worker.log');store=store or D/('journal_'+str(counter));cmd=[sys.executable,'-B',str(ENTRY),'--store',str(store),'run','--log',str(log),'--timeout',str(timeout)]
 if managed:cmd+=['--managed-task',task]
 if extra:cmd+=extra
 cmd+=['--',*(argv or manifest['commands'][task])];proc=subprocess.Popen(cmd,cwd=D,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);children.append(proc);return {'proc':proc,'command':cmd,'store':store,'log':log}
def finish(h,limit=3):
 stdout,stderr=h['proc'].communicate(timeout=limit);out={'cli_pid':h['proc'].pid,'exitcode':h['proc'].returncode,'command':h['command'],'stdout':stdout,'stderr':stderr,'log':str(h['log']),'log_sha256':sha(h['log']) if h['log'].exists() else None};records=list((h['store']/'operations').glob('*.json'));out['receipts']=[load(x) for x in records];evidence.append(out);return out
def receipt(out):
 vals=[x for x in out['receipts'] if x.get('task_id')]
 if len(vals)!=1:raise AssertionError('one actual managed receipt required')
 return vals[0]
def rejected(name,**kw):
 old=set(markers());v=finish(launch(**kw));ck(name,v['exitcode']!=0 and set(markers())==old,v);return v
observer=threading.Thread(target=observe,daemon=True)
try:
 ck('installed full freeze',all(before_hashes[k]==frozen[k] for k in before_hashes));ck('frozen manifest and dependencies',sha(B/'data/author/probe_registration.json')==freeze_record['probe_registration_sha256'] and all(sha(ROOT/k)==v for k,v in freeze_record['dependency_hashes'].items()));ck('helper and guard unchanged',all(sha(ROOT/k)==activation['protected_baselines'][k]['sha256'] for k in ['tools/journal_runtime.py','tools/blender_workflow_guard.py']));ck('lease supplied',bool(a.lease));ck('old control invariants',protected(load(CONTROL))==protected(baseline));observer.start()
 if a.group==1:
  handles=[launch(t) for t in ['P51_probe_H','P51_probe_H','P51_probe_L1','P51_probe_L2']];results=[finish(h) for h in handles]
  ck('four actual CLI submissions complete',all(x['exitcode']==0 for x in results))
  mk=markers()
  for out in results:
   r=receipt(out);pid=r['pid'];ck('actual workload PID group and argv bound',pid==r['pgid'] and pid in mk and mk[pid]['pgid']==pid and mk[pid]['argv']==r['command'][2:],r)
   ck('workload directly owned by actual journal CLI',any(any(row['pid']==pid and row['ppid']==out['cli_pid'] for row in s['work']) for s in samples))
   ck('canonical and private receipt agree',load(BASE/'operations'/(r['id']+'.json'))==r)
  ck('shared canonical capacity observed',any(len(s['work'])==6 for s in samples) and all(sum(1 for r in s['ledger']['operations'].values() if r['kind']=='heavy' and r['status']=='running')<=1 for s in samples))
  ck('confirmed exits release all slots',not load(BASE/'ledger.json')['operations'] and all(x is None for x in load(BASE/'ledger.json')['slots'].values()))
 elif a.group==2:
  h=launch();wait(lambda:any(v.get('status')=='running' for v in load(BASE/'ledger.json')['operations'].values()));q=launch();wait(lambda:any(v.get('status')=='queued' for v in load(BASE/'ledger.json')['operations'].values()));closed_started=time.monotonic();pause=subprocess.run([sys.executable,'-B',str(ENTRY),'--store',str(D/'pause_journal'),'managed-pause'],capture_output=True,text=True,timeout=2);evidence.append({'pause_exit':pause.returncode,'stdout':pause.stdout,'stderr':pause.stderr});ck('real managed pause closes sole trial',pause.returncode==0 and load(CONTROL)['bounded_trial']['active'] is False);closed=time.monotonic();old=set(markers());rv,qv=finish(h),finish(q);ck('running and queued revoked',rv['exitcode']!=0 and qv['exitcode']!=0 and receipt(qv)['pid'] is None);ck('no actual start after committed pause',set(markers())==old and time.monotonic()-closed_started<=3);ck('pause keeps production invariant',load(CONTROL)['user_pause']['active'] is True)
  active(True)
  with J.transaction(BASE):
   blocked=launch();c=load(CONTROL);c['bounded_trial']['active']=False;J.atomic(CONTROL,c)
  v=finish(blocked);ck('same gate closure wins blocked final admission',v['exitcode']!=0 and receipt(v)['pid'] is None);active(True)
 elif a.group==3:
  rejected('omitted managed identification refused',managed=False)
  rejected('caller timeout zero refused',timeout=0)
  rejected('unknown task ID refused',task='P51_not_registered',argv=manifest['commands']['P51_probe_H'])
  rejected('altered real argv refused',argv=manifest['commands']['P51_probe_H']+['unregistered'])
  rejected('probe ID cannot authorize Blender',argv=['blender','--version'])
  rejected('outside registered log root refused',log=D/'wrong_root.log')
  saved=copy.deepcopy(load(CONTROL)['bounded_trial']);mutation(lambda c:c['bounded_trial'].__setitem__('hard_stop_at','2000-01-01T00:00:00+00:00'));rejected('known expired trial refused');mutation(lambda c:c.__setitem__('bounded_trial',saved))
  mutation(lambda c:c['bounded_trial'].__setitem__('id','P51_WRONG_TRIAL'));rejected('wrong trial refused');mutation(lambda c:c.__setitem__('bounded_trial',saved))
  mutation(lambda c:c['tasks']['P51_probe_H']['output_roots'].__setitem__(0,str(D/'unregistered_output')));rejected('output root binding refused');mutation(lambda c:c['tasks'].__setitem__('P51_probe_H',copy.deepcopy(manifest['tasks']['P51_probe_H'])))
  ck('request errors did not latch unknown',not list((BASE/'denials').iterdir()))
 elif a.group==4:
  original=LOG/(f'g4_{a.version}_existing.log');original.write_bytes(b'P51 preserve these exact prior bytes\n');before=original.read_bytes();rejected('existing exclusive log refused',log=original);ck('existing log bytes preserved',original.read_bytes()==before)
  h=launch();pid=wait(lambda:next((x['pid'] for x in load(BASE/'ledger.json')['operations'].values() if x['status']=='running'),None));wait(lambda:pid in markers());os.kill(pid,signal.SIGKILL);v=finish(h);r=receipt(v);ck('actual nonzero exit cannot be success',v['exitcode']!=0 and r['status']=='cancelled' and r['confirmed'] is True and r['exitcode']!=0,r)
  ordinary=finish(launch(argv=[sys.executable,'-B','-c','print("P51_ordinary_compatibility")'],managed=False));ck('ordinary unrelated run unchanged',ordinary['exitcode']==0 and 'P51_ordinary_compatibility' in Path(ordinary['log']).read_text());again=finish(launch());ck('same registered argv gets distinct operation and log',again['exitcode']==0 and receipt(again)['id']!=r['id'])
 elif a.group==6:
  token=B/'data/review/binding_token.txt';original=token.read_bytes();token.write_bytes(original+b'changed only for final deliberate input uncertainty\n')
  try:v=rejected('changed authorized dependency refused')
  finally:token.write_bytes(original)
  r=receipt(v);ck('dependency damage retains actual Unknown',r['status']=='stop_unconfirmed' and r['confirmed'] is False,r);denials={str(x):sha(x) for x in (BASE/'denials').iterdir()};ck('immutable canonical denial exists',bool(denials));v2=rejected('fresh other store denied after input restored',store=D/'different_store');ck('old denial unchanged across new process/store',all(sha(Path(path))==digest for path,digest in denials.items()));active(False);active(True);rejected('restored control cannot clear Unknown',store=D/'reopened_store');ck('Unknown retained after control restoration',all(sha(Path(path))==digest for path,digest in denials.items()))
 else:raise ValueError('group5 is root-owned transition, no local mutation route')
except BaseException:failure=traceback.format_exc()
finally:
 if observer.is_alive():
  known.update(set(markers())-prior_markers)
  try:
   rows,_=query()
   for group in known:
    if any(x['pgid']==group for x in rows):
     try:os.killpg(group,signal.SIGKILL)
     except ProcessLookupError:pass
  except BaseException as e:
   if failure is None:failure=repr(e)
 cleanup=[]
 for child in children:
  if child.poll() is None:
   try:child.communicate(timeout=2)
   except subprocess.TimeoutExpired:child.terminate();child.communicate(timeout=.5)
  cleanup.append({'pid':child.pid,'exitcode':child.returncode})
 done.set()
 if observer.is_alive():observer.join(timeout=.8)
 remaining=None
 try:rows,_=query();remaining=[x for x in rows if x['pgid'] in known]
 except BaseException as e:
  if failure is None:failure=repr(e)
 if remaining and failure is None:failure='owned groups remain'
 if observer_error and failure is None:failure=observer_error[-1]
 try:
  with J.transaction(BASE):
   current=load(CONTROL)
   if protected(current)!=protected(baseline):raise RuntimeError('unrelated control changed; not restoring')
   tmp=CONTROL.with_name(CONTROL.name+'.p51review.tmp');tmp.write_bytes(initial_control);os.replace(tmp,CONTROL)
 except BaseException as e:
  if failure is None:failure='control restoration: '+repr(e)
 after=bound_hashes();elapsed=time.monotonic()-start
 if elapsed+(1.120688166 if a.group==2 and a.version!='initial' else 0)>{1:5,2:8,3:4,4:5,6:7}[a.group] and failure is None:failure='group elapsed cap exceeded'
 for item in evidence:
  for rec in item.get('receipts',[]):
   if any(v>.20 for v in rec.get('query_times',[])) or any(v>.10 for v in rec.get('refresh_intervals',[])) or any(v['wait_s']>.50 or v['held_s']>.20 for v in rec.get('metadata_locks',[])):
    if failure is None:failure='actual backend query/refresh/gate bound exceeded'
 if any(v['wait_s']>.50 or v['held_s']>.20 for v in J.LOCK_METRICS) and failure is None:failure='review control gate bound exceeded'
 out={'group':a.group,'version':a.version,'started_utc':utc,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':elapsed,'lease':a.lease,'installed_hashes_before':before_hashes,'installed_hashes_after':after,'checks':checks,'evidence':evidence,'samples':samples,'observer_error':observer_error,'observer_joined':not observer.is_alive(),'observer_process':observer_process_receipt,'cleanup':cleanup,'remaining_owned_groups':remaining,'control_original_sha256':hashlib.sha256(initial_control).hexdigest(),'control_final_sha256':sha(CONTROL),'gate_metrics':J.LOCK_METRICS,'failure':failure,'passed':failure is None and before_hashes==after and remaining==[]};(D/'result.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k] for k in ['group','version','elapsed_s','passed','failure','remaining_owned_groups','installed_hashes_after']}));raise SystemExit(0 if out['passed'] else 1)
