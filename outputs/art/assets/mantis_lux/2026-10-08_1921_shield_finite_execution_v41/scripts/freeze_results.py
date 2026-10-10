"""Metadata-only freeze of the actual one-run results, without any geometry replay."""
from pathlib import Path
import json,sys
from evidence import sha
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
packet_path=R/'data/final_handoff.json'
if len(sys.argv)>1 and sys.argv[1]=='verify':
 p=json.loads(packet_path.read_text())
 for r in p['files']+p['inputs']:
  f=Path(r['path']) if r.get('absolute') else ROOT/r['path'];assert sha(f)==r['sha256'],r['path']
 print(json.dumps({'status':'all_result_packet_references_match','files':len(p['files']),'inputs':len(p['inputs']),'sha256':sha(packet_path)}));sys.exit(0)
assert not packet_path.exists(),'Never overwrite fixed results'
assert (R/'data/execution_started.json').exists(),'No execution to freeze'
reg=json.loads((R/'data/registration_request.json').read_text());refs=reg['inputs']+reg['scripts']+reg['scope_records']+reg['runtime_dependencies']
for r in refs:
 f=Path(r['path']) if r.get('absolute') else ROOT/r['path'];assert sha(f)==r['sha256'],r['path']
watch=json.loads((R/'data/supervisor_result.json').read_text());result=json.loads((R/'data/numeric_result.json').read_text()) if (R/'data/numeric_result.json').exists() else None
if result:
 for block in result['blocks'].values():assert sha(R/block['path'])==block['sha256'],block['path']
first=result['first_failure'] if result else {'category':'RESOURCE_STOP_OR_INTERRUPTION','code':'worker_final_record_unavailable','supervisor':watch['stop']}
status='numeric_complete_pending_C' if result and not first and watch['status']=='completed' and not watch['input_mismatches_after'] else 'stopped_pending_C'
state=json.loads((R/'data/state.json').read_text());state.update(status=status,numeric_executions=1,numeric_execution_budget_remaining=0,model_budget=0,model_executions=0,first_failure=first,new_geometry_executed=True,C='pending',actual_evaluated='unverified',reopened='unverified',visual='unverified',next='P verifies fixed packet, C independently reviews, A decides any next stage; no rerun');(R/'data/state.json').write_text(json.dumps(state,indent=2)+'\n')
lines=['# B41 one bounded numeric execution — actual result','', 'Status: '+status, '', 'Numeric executions: 1/1. Model executions: 0. Historical B37 unchanged. No automatic retry.', '', 'Registration SHA: '+sha(R/'data/registration_request.json'), '', 'Worker outcome: '+(result['status'] if result else 'no final worker record'), '', 'First failure: '+(json.dumps({k:v for k,v in first.items() if k!='witness'},ensure_ascii=False) if first else 'none'), '', 'Exact witness: data/first_failure.json; full numeric scope: data/numeric_result.json; resource evidence: data/supervisor_result.json and data/resource_samples.jsonl.', '', 'Completed: '+json.dumps(result['completed'] if result else [],ensure_ascii=False), '', 'Unperformed: '+json.dumps(result['unperformed'] if result else ['worker scope unknown after interruption'],ensure_ascii=False), '', 'Wall seconds: '+str(watch['elapsed_seconds'])+'. Sampled peak tree RSS bytes: '+str(watch['sampled_peak_tree_rss_bytes'])+'. Sampling is not a kernel peak or a hard RSS guarantee.', '', 'Simulated numeric evidence only. Eeval is null; actual stored/evaluated/reopened/visual values remain unverified. No new model/Blender/render/export produced. Author result is not independent C acceptance.', '', 'P owns registry/index and forwards fixed evidence to C. Actual feasibility beyond completed stages remains unknown.']
(R/'reports/RESULT.md').write_text('\n'.join(lines)+'\n')
excluded={'data/final_handoff.json','logs/11_freeze_results.log','logs/12_verify_result_packet.log','logs/13_sync.log','logs/14_lesson.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in excluded]
packet={'task':reg['task'],'status':status,'registration_sha256':sha(R/'data/registration_request.json'),'numeric_executions':1,'numeric_budget_remaining':0,'model_executions':0,'model_budget':0,'files':files,'inputs':reg['inputs']+reg['runtime_dependencies'],'first_failure':None if first is None else {k:v for k,v in first.items() if k!='witness'},'result_path':'data/numeric_result.json' if result else None,'scope':'one production numeric execution, no model','C':'pending','A_next_stage':'pending','excluded_live_logs':sorted(excluded-{'data/final_handoff.json'})};packet_path.write_text(json.dumps(packet,indent=2)+'\n');print(json.dumps({'status':status,'files':len(files),'inputs':len(packet['inputs']),'sha256':sha(packet_path)}))
