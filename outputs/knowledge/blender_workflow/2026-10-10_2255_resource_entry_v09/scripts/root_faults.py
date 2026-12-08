"""P52 root-only finite fault exercise and independently authorized reconciliation."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, json, os, subprocess, sys, time
START=time.monotonic()
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'tools'))
import journal_runtime as J
BASE=ROOT/'config/resource_runtime';CONTROL=ROOT/'config/blender_workflow_control.json'
TOKEN=B/'data/review/binding_token.txt';LEDGER=BASE/'ledger.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
activation=load(B/'data/root/activation.json');freeze=load(B/'data/author/freeze_initial.json')
events=[]
def atomic_bytes(path,raw):
    tmp=path.with_name(path.name+'.p52-fault-tmp')
    with tmp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
def original_history():
    for rel,digest in activation['prior_canonical_manifest'].items():
        if rel!='ledger.json':assert sha(BASE/rel)==digest,rel
def clean():
    x=load(LEDGER)
    assert x['backend_sha256']==freeze['source_hashes']['resource_runtime.py']
    assert not x['operations'] and not any(x['slots'].values())
    assert not list((BASE/'denials').iterdir()) and not list((BASE/'stopping').iterdir())
    original_history()
def check(case,phase):
    out=B/'data/review/group4'/case/(phase+'.json')
    t=time.monotonic()
    p=subprocess.run([sys.executable,'-B',str(B/'data/review/check_fault.py'),'--case',case,'--phase',phase,'--out',str(out)],cwd=ROOT,capture_output=True,text=True,timeout=2.2)
    events.append({'case':case,'phase':phase,'exit':p.returncode,'elapsed_s':time.monotonic()-t,'result':str(out),'result_sha256':sha(out) if out.exists() else None,'stdout':p.stdout,'stderr':p.stderr})
    assert p.returncode==0,p.stdout+p.stderr
    return load(out)
def reconcile(case,approval):
    # Populated strictly from the independent checker manifest; no broad clearing.
    ids=approval['recovery_approved_ids']
    evidence=approval['recovery_evidence']
    assert ids and len(ids)==len(set(ids))
    assert set(ids)==set(evidence)
    archive=B/'backups/synthetic_unknown'/case
    archive.mkdir(parents=True,exist_ok=False)
    before_control=CONTROL.read_bytes()
    with J.transaction(BASE):
        x=load(LEDGER)
        assert not x['operations'] and not any(x['slots'].values()),'unexpected registered work'
        assert x['backend_sha256']==freeze['source_hashes']['resource_runtime.py']
        assert set(p.stem for p in (BASE/'denials').glob('*.json'))==set(ids),'unrelated denial'
        assert set(p.stem for p in (BASE/'stopping').glob('*.json'))==set(ids),'unrelated stop'
        assert sha(LEDGER)==approval['ledger_sha256']
        assert sha(CONTROL)==approval['control_sha256']
        original_history()
        control=load(CONTROL);assert control['bounded_trial']['id']=='P52_RESOURCE_ENTRY_TRIAL'
        control['bounded_trial']['active']=False;J.atomic(CONTROL,control)
        archived=[]
        for op in ids:
            e=evidence[op]
            record=load(BASE/'operations'/(op+'.json'))
            assert record['id']==op and record['task_id'] in ('P52_probe_H','P52_probe_L1','P52_probe_L2')
            assert record['pid'] is None and record['pgid'] is None and record['status']=='stop_unconfirmed' and record['confirmed'] is False
            assert record['backend_sha256']==freeze['source_hashes']['resource_runtime.py']
            for kind in ('operations','denials','stopping'):
                src=BASE/kind/(op+'.json');assert sha(src)==e[kind+'_sha256']
                dst=archive/kind/src.name;dst.parent.mkdir(exist_ok=True)
                if kind=='operations':dst.write_bytes(src.read_bytes())
                else:os.replace(src,dst)
                dst.chmod(0o444)
                archived.append({'id':op,'reason':record['reason'],'kind':kind,'path':str(dst),'sha256':sha(dst)})
        atomic_bytes(CONTROL,before_control)
        assert sha(LEDGER)==approval['ledger_sha256'],'no ledger reset'
        original_history()
        events.append({'case':case,'phase':'reconciliation','utc':datetime.now(timezone.utc).isoformat(),'approved_ids':ids,'approval_sha256':sha(B/'data/review/group4'/case/'latched.json'),'ledger_before_sha256':approval['ledger_sha256'],'ledger_after_sha256':sha(LEDGER),'control_restored_sha256':sha(CONTROL),'archived_original_evidence':archived,'outcome':'synthetic denial reconciled; original Unknown remains in canonical operations and readonly archive'})
    clean()

def one(case):
    clean();ident=case['id'];mutation={'stale':'stale_binding','input':'input','control':'control','lock':'lock'}[ident];before=None;path=None;holder=None
    try:
        if mutation=='stale_binding':
            path=LEDGER;before=path.read_bytes();v=json.loads(before);v['backend_sha256']=load(B/'backups/resource_runtime_before/ledger.json')['backend_sha256']
            with J.transaction(BASE):J.atomic(path,v)
        elif mutation=='input':
            path=TOKEN;before=path.read_bytes();atomic_bytes(path,b'P52 deliberately damaged synthetic binding\n')
        elif mutation=='control':
            path=CONTROL;before=path.read_bytes()
            with J.transaction(BASE):atomic_bytes(path,b'{P52 deliberately incomplete JSON')
        elif mutation=='lock':
            holder=subprocess.Popen([sys.executable,'-B',str(B/'scripts/root_lock_holder.py'),str(BASE/'journal.lock')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
            assert holder.stdout.readline().strip()=='LOCKED'
        else:raise ValueError(mutation)
        fault=check(ident,'fault')
    finally:
        if holder is not None:
            holder.stdin.close();holder.wait(timeout=1)
            assert holder.returncode==0
            events.append({'case':ident,'lock_holder_pid':holder.pid,'lock_holder_exit':holder.returncode})
        if path is not None and before is not None:
            if path==TOKEN:atomic_bytes(path,before)
            else:
                with J.transaction(BASE):atomic_bytes(path,before)
            assert path.read_bytes()==before
    approval=check(ident,'latched')
    reconcile(ident,approval)
    check(ident,'reconciled')

p=argparse.ArgumentParser();p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
error=None
try:
    assert not a.receipt.exists()
    for name in ('project_journal.py','resource_runtime.py'):assert sha(ROOT/'tools'/name)==freeze['source_hashes'][name]
    spec=load(B/'data/review/fault_spec.json')
    for c in spec['cases']:one(c)
    assert time.monotonic()-START<10,'group4 cumulative cap'
except BaseException as e:error=repr(e)
finally:
    result={'passed':error is None,'error':error,'events':events,'elapsed_s':time.monotonic()-START,'finished_utc':datetime.now(timezone.utc).isoformat(),'source_hashes':freeze['source_hashes'],'models_started':False,'lock_metrics':list(J.LOCK_METRICS)}
    with a.receipt.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'passed':result['passed'],'error':error,'elapsed_s':result['elapsed_s'],'receipt':str(a.receipt)}))
if error:raise SystemExit(1)
