"""P51 read-only close audit after root rollback. No behavioral fixture runs."""
from pathlib import Path
import datetime, hashlib, json, os, subprocess, time
t=time.monotonic();B=Path(__file__).resolve().parents[2];ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file());D=B/'data/review';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(p.read_text());issues=[]
def ck(name,good):
 if not good:issues.append(name)
activation=load(B/'data/root/activation.json');freeze=load(B/'data/author/freeze_initial.json');protected=[]
for rel,v in activation['protected_baselines'].items():
 actual=sha(ROOT/rel);protected.append({'path':rel,'expected_sha256':v['sha256'],'actual_sha256':actual});ck('restored '+rel,actual==v['sha256'])
ck('installed backend absent',not (ROOT/'tools/resource_runtime.py').exists());ck('parked backend exact frozen bytes',sha(B/'backups/resource_runtime.final_rollback.py')==freeze['source_hashes']['resource_runtime.py'])
sources={name:sha(ROOT/path) for name,path in freeze['source_paths'].items()};ck('candidate source remains frozen',sources==freeze['source_hashes'])
for rel,digest in freeze['dependency_hashes'].items():ck('frozen dependency '+rel,sha(ROOT/rel)==digest)
inputs=load(ROOT/'outputs/knowledge/blender_workflow/2026-10-10_1520_resource_entry_plan_v51/data/inputs.json')['inputs'];input_results=[]
for name,v in inputs.items():
 actual=sha(ROOT/v['path']);input_results.append({'name':name,'path':v['path'],'expected_sha256':v['sha256'],'actual_sha256':actual});ck('protected input '+name,actual==v['sha256'])
root_receipt_path=B/'data/root/final_rollback_receipt.json';root_receipt=load(root_receipt_path);ck('root safety rollback completed',root_receipt['passed'] is True and root_receipt['action']=='rollback_final')
root_op_path=B/'data/root/journal/operations/0756dab1cd99486e8de593846b7e14a4.json';root_op=load(root_op_path);ck('root rollback journal completed',root_op['status']=='completed' and root_op['confirmed'] is True and root_op['exitcode']==0)
groups=[];samples=[];pids=set();pgids=set();fixture_s=0;actual_query=[];refresh=[];locks=[];control_reads=[]
for name in ['g1_initial','g2_initial','g2_observer_fixed','g3_initial','g4_initial']:
 path=D/name/'result.json';r=load(path);fixture_s+=r['elapsed_s'];ck(name+' exact source',r['installed_hashes_before']==r['installed_hashes_after']==sources);ck(name+' cleaned',r['remaining_owned_groups']==[] and r['observer_joined'] and all(type(x['exitcode']) is int for x in r['cleanup']));ck(name+' original control restored',r['control_original_sha256']==r['control_final_sha256'])
 if name!='g2_initial':ck(name+' passed',r['passed'] is True)
 else:ck('original observer failure retained',r['passed'] is False and 'observer gap exceeded.10' in r['failure'])
 groups.append({'name':name,'passed':r['passed'],'elapsed_s':r['elapsed_s'],'failure':r['failure'],'assertions':len(r['checks']),'result_sha256':sha(path),'remaining_owned_groups':r['remaining_owned_groups'],'observer_joined':r['observer_joined'],'observer_process':r.get('observer_process')})
 pids.update(x['pid'] for x in r['cleanup'])
 if r.get('observer_process'):pids.add(r['observer_process']['pid']);ck(name+' observer reaped',r['observer_process']['exitcode']==0)
 for sample in r['samples']:
  for row in sample['work']:pids.add(row['pid']);pgids.add(row['pgid'])
 if name!='g2_initial':samples.extend(r['samples'])
 for item in r['evidence']:
  for rec in item.get('receipts',[]):
   actual_query.extend(rec.get('query_times',[]));refresh.extend(rec.get('refresh_intervals',[]));locks.extend(rec.get('metadata_locks',[]));control_reads.extend(v['control_read_s'] for v in rec.get('control_metrics',[]) if 'control_read_s' in v)
metrics={'final_selected_observer_gap_s':max(x['gap_s'] or 0 for x in samples),'final_selected_observer_query_s':max(x['query_s'] for x in samples),'sampled_workload_process_peak':max(len(x['work']) for x in samples),'sampled_workload_rss_kib_peak':max(x['rss_kib'] for x in samples),'backend_query_s':max(actual_query),'backend_refresh_s':max(refresh),'backend_gate_wait_s':max(x['wait_s'] for x in locks),'backend_gate_hold_s':max(x['held_s'] for x in locks),'control_read_parse_s':max(control_reads),'original_failed_observer_gap_s':max(s['gap_s'] or 0 for s in load(D/'g2_initial/result.json')['samples'])}
ck('executed backend bounds',metrics['backend_query_s']<=.20 and metrics['backend_refresh_s']<=.10 and metrics['backend_gate_wait_s']<=.50 and metrics['backend_gate_hold_s']<=.20)
current=[];prior=[]
for path in (D/'journal/operations').glob('*.json'):
 op=load(path)
 if op.get('pid')==os.getpid() and str(Path(__file__).resolve()) in [str(Path(x).resolve()) for x in op.get('command',[])]:
  current.append({'id':op['id'],'pid':op['pid'],'status':op['status'],'reason':'This close audit is still active; excluded by exact PID and command. Read its completed receipt after return.'});continue
 ck('prior review command exited '+op['id'],op.get('status')=='completed' and op.get('confirmed') is True and type(op.get('exitcode')) is int);prior.append({'id':op['id'],'status':op['status'],'confirmed':op.get('confirmed'),'exitcode':op.get('exitcode'),'outer_s':op.get('finished',0)-op.get('started',0),'receipt_sha256':sha(path)})
 if op.get('pid'):pids.add(op['pid'])
 if op.get('pgid'):pgids.add(op['pgid'])
ck('one exact active audit excluded',len(current)==1)
cp=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,stat=,rss='],capture_output=True,text=True,check=True,timeout=.5);remaining=[]
for line in cp.stdout.splitlines():
 pid,ppid,pgid,stat,rss=line.split()
 if int(pid) in pids or int(pgid) in pgids:remaining.append({'pid':int(pid),'pgid':int(pgid),'stat':stat})
ck('fresh owned process and group query empty',remaining==[])
ledger=load(ROOT/'config/resource_runtime/ledger.json');ck('no active canonical operation',ledger['operations']=={} and all(x is None for x in ledger['slots'].values()))
ck('groups5and6 not run',not (D/'rollback_result.json').exists() and not any(D.glob('g6_*/result.json')))
logs={str(x.relative_to(B)):x.stat().st_size for x in (B/'logs').rglob('*.log')};size=sum(x.stat().st_size for x in B.rglob('*') if x.is_file());ck('logs<=1MiB',all(x<=1048576 for x in logs.values()));ck('batch<=8MiB',size<=8388608)
out={'audited_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'metadata_audit_passed':not issues,'metadata_issues':issues,'task_decision':'FAIL_INCOMPLETE_STATIC_INPUT_PERSISTENCE','source_hashes':sources,'protected_baselines':protected,'protected_inputs':input_results,'executed_groups':groups,'unrun_groups':[5,6],'metrics':metrics,'remaining_owned_processes':remaining,'canonical_ledger_sha256':sha(ROOT/'config/resource_runtime/ledger.json'),'canonical_denials':[x.name for x in (ROOT/'config/resource_runtime/denials').iterdir()],'root_safety_rollback_sha256':sha(root_receipt_path),'root_safety_rollback_operation_sha256':sha(root_op_path),'root_safety_rollback_is_not_group5_acceptance':True,'prior_review_commands':prior,'excluded_current_operation':current,'cost':{'prior_execution_s':46.508891223,'author_p51_execution_s':freeze['author_execution_seconds'],'review_p51_execution_s':fixture_s,'p51_new_execution_s':fixture_s+freeze['author_execution_seconds'],'cumulative_execution_s':46.508891223+fixture_s+freeze['author_execution_seconds'],'group2_cumulative_s':sum(x['elapsed_s'] for x in groups if x['name'].startswith('g2_'))},'log_sizes':logs,'batch_bytes_before_receipt':size,'static_finding_sha256':sha(D/'late_static_input_window.json'),'metadata_inner_s':time.monotonic()-t};(D/'close_audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k] for k in ['task_decision','metadata_audit_passed','metadata_issues','cost','remaining_owned_processes','metrics','metadata_inner_s']}));raise SystemExit(0 if not issues else 1)
