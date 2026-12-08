from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
START=time.monotonic();B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file());R=B/'data/review';BASE=ROOT/'config/resource_runtime';checks=[];errors=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def ck(n,v):checks.append({'name':n,'passed':bool(v)});errors.extend([] if v else [n])
f=load(B/'data/author/freeze_initial.json');activation=load(B/'data/root/activation.json');inputs=load(ROOT/activation['inputs_path']);source_actual={n:sha(ROOT/p) for n,p in f['source_paths'].items()};ck('all frozen sources unchanged',source_actual==f['source_hashes'])
for n in ['project_journal.py','resource_runtime.py']:ck('installed reviewed '+n,sha(ROOT/'tools'/n)==f['source_hashes'][n])
protected=[]
for n,e in inputs['inputs'].items():
 actual=sha(ROOT/e['path']);allowed=n in ['journal','canonical_ledger'];protected.append({'name':n,'path':e['path'],'original_sha256':e['sha256'],'actual_sha256':actual,'authorized_change':allowed});ck('protected input '+n,allowed or actual==e['sha256'])
for rel,h in activation['prior_canonical_manifest'].items():
 if rel!='ledger.json':ck('old canonical byte preservation '+rel,sha(BASE/rel)==h)
ledger=load(BASE/'ledger.json');ck('clean canonical source binding',ledger['backend_sha256']==f['source_hashes']['resource_runtime.py']);ck('settled canonical',not ledger['operations'] and all(v is None for v in ledger['slots'].values()) and not list((BASE/'denials').iterdir()) and not list((BASE/'stopping').iterdir()))
control=load(ROOT/'config/blender_workflow_control.json');ck('production paused no temporary probes',control['project_phase']=='user_paused' and control['user_pause']['active'] is True and not any(k.startswith('P52_probe_') for k in control['tasks']))
final=load(B/'data/root/final_control_receipt.json');ck('root final control restoration passed',final['passed']);rootops={}
for op in ['d2f3cce3b40f4175803ea98d44ce08ad','c00dbf8481454aa1b41371533bfadd2c','937c5583bb3644d99746de5f0501dcff','3d6c33c9356947aa9e6a9390ef981aa4']:
 p=B/'data/root/journal/operations'/(op+'.json');v=load(p);ck('root command finished '+op,v['status']=='completed' and v['exitcode']==0 and v['confirmed'] is True);rootops[op]={'sha256':sha(p),'status':v['status'],'exitcode':v['exitcode']}
files={str(p.relative_to(B)):p.stat().st_size for p in B.rglob('*') if p.is_file()};log_sizes={n:s for n,s in files.items() if n.startswith('logs/')};total=sum(files.values());ck('each log <= 1 MiB',max(log_sizes.values(),default=0)<=1048576);ck('batch <= 8 MiB at audit',total<=8388608)
groups={load(p)['pgid'] for p in (R/'probe_markers').rglob('*.ready.json')};observe=load(R/'group3/observer.json');observer_pid=observe['pid'];ps=subprocess.run(['/bin/ps','-axo','pid=,pgid='],capture_output=True,text=True,timeout=.2,check=True);rows=[tuple(map(int,x.split())) for x in ps.stdout.splitlines()];remaining=[{'pid':pid,'pgid':pg} for pid,pg in rows if pg in groups or pid==observer_pid];ck('owned workload groups and observer gone',not remaining)
faults=load(B/'data/root/canonical_faults_receipt.json');archive_evidence=[]
for e in faults['events']:
 if e.get('phase')=='reconciliation':
  for a in e['archived_original_evidence']:
   path=Path(a['path']);ck('readonly Unknown archive '+a['id']+' '+a['kind'],sha(path)==a['sha256'] and path.stat().st_mode&0o222==0);archive_evidence.append(a)
  for op in e['approved_ids']:
   rec=load(BASE/'operations'/(op+'.json'));ck('original canonical Unknown retained '+op,rec['status']=='stop_unconfirmed' and rec['confirmed'] is False and rec['pid'] is None)
for case in ['mismatch','missing','oserror']:
 result=load(R/'group1'/case/'result.json');op=result['receipt']['id'];ck('private original Unknown retained '+case,(R/'group1'/case/'canonical/denials'/(op+'.json')).exists())
completed=[];excluded=[]
for p in (R/'journal/operations').glob('*.json'):
 v=load(p)
 if str(Path(__file__).resolve()) in [str((ROOT/x).resolve()) for x in v.get('command',[]) if x.endswith('close_audit.py')]:
  ck('audit exclusion is current running command',v['status']=='running');excluded.append({'id':v['id'],'reason':'this active metadata close audit; terminal receipt checked after return','sha256_while_running':sha(p)});continue
 ck('completed review wrapper '+v['id'],v['status']=='completed' and v['exitcode']==0 and v['confirmed'] is True);completed.append({'id':v['id'],'sha256':sha(p)})
ck('exact one active audit exclusion',len(excluded)==1)
g1=load(R/'group1_result.json')['elapsed_s'];g2=load(R/'group2_result.json')['elapsed_s'];g3=load(R/'group3_smoke_result.json')['elapsed_s']+load(B/'data/root/rollback_exercise_receipt.json')['elapsed_s'];g4=faults['elapsed_s'];costs=[g1,g2,g3,g4];ck('group cumulative caps',all(t<=cap for t,cap in zip(costs,[7,3,6,10])));ck('review cumulative cap',sum(costs)<=26)
metrics={'observer_max_gap_s':max((x['gap_s'] or 0 for x in observe['samples']),default=0),'observer_max_query_s':max((x['query_s'] for x in observe['samples']),default=0),'observer_peak_workload_count':max((len(x['work']) for x in observe['samples']),default=0),'observer_peak_rss_kib':max((x['rss_kib'] for x in observe['samples']),default=0)}
result={'passed':not errors,'errors':errors,'checks':checks,'source_hashes':source_actual,'protected_inputs':protected,'old_canonical_manifest_count':len(activation['prior_canonical_manifest']),'control_sha256':sha(ROOT/'config/blender_workflow_control.json'),'ledger_sha256':sha(BASE/'ledger.json'),'root_operations':rootops,'archive_evidence':archive_evidence,'owned_groups':sorted(groups),'observer_pid':observer_pid,'remaining_processes':remaining,'log_sizes':log_sizes,'batch_bytes_at_audit':total,'metrics':metrics,'review_wrappers':completed,'current_audit_exclusion':excluded,'group_seconds':costs,'review_execution_seconds':sum(costs),'author_execution_seconds':f['author_execution_seconds'],'combined_new_seconds':sum(costs)+f['author_execution_seconds'],'cumulative_seconds':activation['prior_execution_seconds']+sum(costs)+f['author_execution_seconds'],'metadata_audit_seconds':time.monotonic()-START,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};(R/'close_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['passed','errors','batch_bytes_at_audit','group_seconds','review_execution_seconds','cumulative_seconds','metadata_audit_seconds']}));sys.exit(0 if result['passed'] else 1)
