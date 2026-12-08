from pathlib import Path
import argparse,datetime,hashlib,json,subprocess,sys,time
B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file());R=B/'data/review';BASE=ROOT/'config/resource_runtime';p=argparse.ArgumentParser();p.add_argument('--case',required=True);p.add_argument('--phase',choices=['fault','latched','reconciled'],required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();start=time.monotonic();checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def ck(name,v):checks.append({'name':name,'passed':bool(v)});assert v,name
f=load(B/'data/author/freeze_initial.json');result={'case':a.case,'phase':a.phase,'source_hashes':f['source_hashes'],'checks':checks};passed=False
try:
 for name in ['project_journal.py','resource_runtime.py']:ck('installed exact '+name,sha(ROOT/'tools'/name)==f['source_hashes'][name])
 if a.phase=='reconciled':
  ledger=load(BASE/'ledger.json');ck('no outstanding operations',not ledger['operations']);ck('all slots free',all(x is None for x in ledger['slots'].values()));ck('no unaccounted denial',not list((BASE/'denials').glob('*')));ck('no stopping residue',not list((BASE/'stopping').glob('*')));ck('new source binding retained',ledger['backend_sha256']==f['source_hashes']['resource_runtime.py'])
 else:
  manifest=load(B/'data/author/probe_registration.json');store=R/'group4'/a.case/('store_'+a.phase);log=B/'logs/review'/('g4_'+a.case+'_'+a.phase+'.log');argv=[sys.executable,'-B',str(ROOT/'tools/project_journal.py'),'--store',str(store),'run','--log',str(log),'--timeout','2','--managed-task','P52_probe_H','--',*manifest['commands']['P52_probe_H']];cp=subprocess.run(argv,capture_output=True,text=True,timeout=2.5);receipts=list((store/'operations').glob('*.json'));ck('exactly one real CLI receipt',len(receipts)==1);receipt=load(receipts[0]);result.update(argv=argv,cli_exit=cp.returncode,stdout=cp.stdout,stderr=cp.stderr,receipt=receipt,receipt_path=str(receipts[0]),receipt_sha256=sha(receipts[0]));ck('no actual workload spawned',receipt['pid'] is None and receipt['pgid'] is None);ck('no workload log reserved',not log.exists())
  if a.phase=='fault':
   expected={'stale':'invalid canonical ledger','input':'registered evidence unavailable or changed','control':'unreadable durable record','lock':'journal metadata lock unavailable'}[a.case];ck('specific fault reason observed',expected in receipt['reason']);ck('unconfirmed typed result',cp.returncode==125 and receipt['status']=='stop_unconfirmed' and receipt['confirmed'] is False);denial=BASE/'denials'/(receipt['id']+'.json');ck('canonical denial persisted',denial.exists());result.update(denial_path=str(denial),denial_sha256=sha(denial))
  else:
   prior=load(R/'group4'/a.case/'fault.json');ck('restored dependency does not clear Unknown',cp.returncode!=0 and 'canonical or journal admission denied' in receipt['reason']);ck('original denial bytes preserved',sha(Path(prior['denial_path']))==prior['denial_sha256']);ck('different store fresh CLI',str(store)!=str(Path(prior['receipt_path']).parents[1]));ledger=load(BASE/'ledger.json');ck('pre-registration fault leaves empty ledger',not ledger['operations'] and all(v is None for v in ledger['slots'].values()));ck('source binding restored before recovery',ledger['backend_sha256']==f['source_hashes']['resource_runtime.py']);control=ROOT/'config/blender_workflow_control.json';ck('original probe control bytes restored',control.read_bytes()==(B/'data/root/installed_probe_control.json').read_bytes());ck('input token restored',sha(R/'binding_token.txt')==f['dependency_hashes'][str((R/'binding_token.txt').relative_to(ROOT))]);activation=load(B/'data/root/activation.json')
   for rel,digest in activation['prior_canonical_manifest'].items():
    if rel not in ('ledger.json','journal.lock'):ck('old receipt retained '+rel,sha(BASE/rel)==digest)
   ids=[prior['receipt']['id']];evidence={}
   for op in ids:
    cr=load(BASE/'operations'/(op+'.json'));ck('exact synthetic Unknown eligible '+op,cr['task_id']=='P52_probe_H' and cr['backend_sha256']==f['source_hashes']['resource_runtime.py'] and cr['pid'] is None and cr['pgid'] is None and cr['status']=='stop_unconfirmed' and cr['confirmed'] is False)
    evidence[op]={kind+'_sha256':sha(BASE/kind/(op+'.json')) if (BASE/kind/(op+'.json')).exists() else None for kind in ['operations','denials','stopping']}
   ck('no unrelated denial',{p.stem for p in (BASE/'denials').glob('*.json')}==set(ids));ck('no unrelated stopping',all(p.stem in ids for p in (BASE/'stopping').glob('*.json')));result.update(recovery_approved_ids=ids,recovery_evidence=evidence,ledger_sha256=sha(BASE/'ledger.json'),control_sha256=sha(control))
 passed=True
except BaseException as e:result['error']=repr(e)
finally:
 result.update(passed=passed,elapsed_s=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat());a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['case','phase','passed','elapsed_s']}))
sys.exit(0 if passed else 1)
