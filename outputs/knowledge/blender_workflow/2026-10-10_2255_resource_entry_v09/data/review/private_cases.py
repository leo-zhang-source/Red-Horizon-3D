from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys,time,types
B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file());R=B/'data/review';C=B/'scripts/candidate';sys.path[:0]=[str(C),str(ROOT/'tools')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
def module(name):
 p=C/(name+'.py');expected=load(B/'data/author/freeze_initial.json')['source_hashes'][name+'.py'];assert sha(p)==expected
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
case=sys.argv[1];start=time.monotonic();d=R/'group1'/case;d.mkdir(parents=True,exist_ok=True);m=module('resource_runtime');m.BASE=d/'canonical';m.CONTROL=d/'control.json';manifest=load(B/'data/author/probe_registration.json');command=manifest['commands']['P52_probe_H'];token=d/'token.txt';checks=[]
def ck(name,v):checks.append({'name':name,'passed':bool(v)});assert v,name
if len(sys.argv)>2 and sys.argv[2]=='reopen':
 before={str(p.relative_to(m.BASE)):sha(p) for p in (m.BASE/'denials').glob('*')};code,receipt=m.execute(d/'store_b',command,B/'logs/review'/('reopen_'+case+'.log'),2,'P52_probe_H',cwd=ROOT)
 ck('fresh process another store refuses admission',code!=0 and receipt['pid'] is None)
 ck('original Unknown bytes retained',all(sha(m.BASE/p)==h for p,h in before.items()))
 save(d/'reopen.json',{'checks':checks,'receipt':receipt,'elapsed_s':time.monotonic()-start});sys.exit(0)
token.write_text('unchanged registered case token\n');control=load(B/'backups/blender_workflow_control.json');control['bounded_trial']=manifest['trial'];control['tasks'].update(manifest['tasks'])
for t in manifest['tasks']:
 for e in control['tasks'][t]['inputs']:
  if e['path'].endswith('/data/review/binding_token.txt'):e.update(path=str(token.relative_to(ROOT)),sha256=sha(token))
save(m.CONTROL,control);m.initialize();real_sig=m.sig;called=[];injected=[];popen_attempts=[];original_subprocess=m.subprocess
if case!='unchanged':
 def guarded_sig(p):
  if p==token and not injected:
   ledger=m.load_ledger()
   if any(x['status']=='reserved' for x in ledger['operations'].values()):
    injected.append(case);save(d/'reserved_before_injection.json',ledger)
    if case=='mismatch':token.write_text('actually changed registered token\n')
    elif case=='missing':token.rename(d/'token.original')
    elif case=='oserror':raise OSError('P52 explicitly injected private stat failure')
  return real_sig(p)
 m.sig=guarded_sig
 def forbidden(*a,**kw):popen_attempts.append(a);raise AssertionError('unexpected workload Popen attempt')
 m.subprocess=types.SimpleNamespace(Popen=forbidden,run=original_subprocess.run)
code,receipt=m.execute(d/'store_a',command,B/'logs/review'/('private_'+case+'.log'),3,'P52_probe_H',cwd=ROOT);ledger=m.load_ledger()
if case=='unchanged':
 ck('unchanged registered input executes',code==0 and receipt['status']=='completed' and receipt['confirmed'] is True)
 ck('unchanged execution frees slots',not ledger['operations'] and all(x is None for x in ledger['slots'].values()))
 rows,_=m.sample(receipt['pid']);ck('successful owned process group exited',not rows)
else:
 ck('injection reached actual reserved final gate',injected==[case]);ck('no workload spawn attempted',not popen_attempts)
 ck('unknown not confirmed cancellation',code==125 and receipt['status']=='stop_unconfirmed' and receipt['confirmed'] is False)
 ck('reservation retained',ledger['operations'][receipt['id']]['status']=='stop_unconfirmed' and ledger['slots']['H1']==receipt['id'])
 ck('durable denial retained',(m.BASE/'denials'/(receipt['id']+'.json')).is_file())
 ck('no log opened before final input verification',not Path(receipt['log']).exists())
 if case=='missing':(d/'token.original').rename(token)
 else:token.write_text('unchanged registered case token\n')
 # Restore exact registered bytes; original durable Unknown must still deny reopen.
 p=subprocess.run([sys.executable,'-B',__file__,case,'reopen'],capture_output=True,text=True,timeout=1)
 ck('fresh process reopens persisted denial',p.returncode==0)
save(d/'result.json',{'passed':True,'evidence_kind':'private backend execution; not installed CLI','source_sha256':sha(C/'resource_runtime.py'),'checks':checks,'receipt':receipt,'elapsed_s':time.monotonic()-start,'popen_attempts':len(popen_attempts),'injected':injected})
print(json.dumps({'case':case,'passed':True,'checks':len(checks),'elapsed_s':time.monotonic()-start}))
