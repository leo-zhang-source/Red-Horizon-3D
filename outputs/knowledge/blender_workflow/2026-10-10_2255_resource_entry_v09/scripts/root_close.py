"""Close only the source-bound P52 narrow repair after independent acceptance."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,time
START=time.monotonic();B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
P=ROOT/'outputs/knowledge/blender_workflow/2026-10-10_2255_resource_entry_plan_v52'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
review_path=B/'data/review/FINAL_REVIEW_RECEIPT.json';review=load(review_path)
assert review['accepted_for_integration'] is True
assert sha(B/'reports/REVIEW.md')==review['report_sha256']
assert sha(B/'data/review/close_audit.json')==review['close_audit_sha256']
activation=load(B/'data/root/activation.json');freeze=load(B/'data/author/freeze_initial.json')
assert sha(B/'data/author/freeze_initial.json')==review['author_freeze_sha256']
assert review['source_hashes']==freeze['source_hashes']
for name,digest in freeze['source_hashes'].items():assert sha(ROOT/freeze['source_paths'][name])==digest
for name in ('project_journal.py','resource_runtime.py'):assert sha(ROOT/'tools'/name)==freeze['source_hashes'][name]
for name,digest in freeze['dependency_hashes'].items():assert sha(ROOT/name)==digest,name
for name,item in load(P/'data/inputs_v2.json')['inputs'].items():
    if name not in ('journal','canonical_ledger'):assert sha(ROOT/item['path'])==item['sha256'],name
for rel,digest in activation['prior_canonical_manifest'].items():
    if rel!='ledger.json':assert sha(ROOT/'config/resource_runtime'/rel)==digest,rel
control=load(ROOT/'config/blender_workflow_control.json');assert control['project_phase']=='user_paused' and control['user_pause']['active'] is True and len(control['tasks'])==102
assert sha(ROOT/'config/blender_workflow_control.json')==activation['protected_baselines']['config/blender_workflow_control.json']['sha256']
base=ROOT/'config/resource_runtime';ledger=load(base/'ledger.json')
assert ledger['backend_sha256']==freeze['source_hashes']['resource_runtime.py'] and not ledger['operations'] and not any(ledger['slots'].values())
assert not list((base/'denials').iterdir()) and not list((base/'stopping').iterdir())
paths=['data/review/group1_result.json','data/review/group2_result.json','data/review/group3_smoke_result.json','data/root/rollback_exercise_receipt.json','data/root/canonical_faults_receipt.json','data/root/final_control_receipt.json']
for rel in paths:assert load(B/rel)['passed'],rel
faults=load(B/'data/root/canonical_faults_receipt.json')
resolved=[]
for event in faults['events']:
    if event.get('phase')!='reconciliation':continue
    for entry in event['archived_original_evidence']:
        path=Path(entry['path']);assert sha(path)==entry['sha256']
        assert path.stat().st_mode & 0o222==0
        if entry['kind']=='operations':assert sha(base/'operations'/path.name)==entry['sha256']
    resolved+=event['approved_ids']
assert len(resolved)==4 and len(set(resolved))==4
costs=[load(B/'data/review/group1_result.json')['elapsed_s'],load(B/'data/review/group2_result.json')['elapsed_s'],load(B/'data/review/group3_smoke_result.json')['elapsed_s']+load(B/'data/root/rollback_exercise_receipt.json')['elapsed_s'],faults['elapsed_s']]
assert all(v<=cap for v,cap in zip(costs,[7,3,6,10]))
author=freeze['author_execution_seconds'];new=author+sum(costs)
assert author<=4 and sum(costs)<=26 and new<=30
cost={'author_s':author,'review_s':sum(costs),'group_s':costs,'new_total_s':new,'prior_s':activation['prior_execution_seconds'],'lineage_total_s':activation['prior_execution_seconds']+new,'lineage_cap_s':120,'root_admin_install_s':load(B/'data/root/install_receipt.json')['elapsed_s'],'root_admin_restore_control_s':load(B/'data/root/final_control_receipt.json')['elapsed_s']}
log_sizes={str(p.relative_to(B)):p.stat().st_size for p in (B/'logs').rglob('*.log')}
assert max(log_sizes.values())<=1048576
batch_bytes=sum(p.stat().st_size for p in B.rglob('*') if p.is_file());assert batch_bytes<8388608
now=datetime.now(timezone.utc);assert now<datetime.fromisoformat(activation['hard_stop'])
receipt={'closed_at':now.isoformat(),'decision':review['decision'],'accepted_for_integration':True,'scope':'P52 bounded resource entry input-Unknown persistence and truthful sync only','signed_review_sha256':sha(review_path),'review_report_sha256':sha(B/'reports/REVIEW.md'),'author_receipt_sha256':sha(B/'data/author/final_receipt.json'),'source_hashes':freeze['source_hashes'],'evidence_sha256':{p:sha(B/p) for p in paths},'installed':True,'control_restored_exact':True,'production_paused':True,'models_started':0,'hard_isolation':'deferred_by_user_not_passed','initial_candidates':1,'code_corrections':0,'test_tool_maintenance':0,'preparation_error_retained':'logs/root/01_activate.log; draft inputs selected before any production mutation; corrected to frozen inputs_v2 before T0','cost':cost,'preT0_preparation_s':activation['pre_T0_preparation_wall_seconds'],'shared_wall_s_from_T0':(now-datetime.fromisoformat(activation['T0'])).total_seconds(),'overlapping_wall_not_added':True,'metadata_close_s':time.monotonic()-START,'canonical_original_receipts_preserved':True,'synthetic_reconciled_ids':resolved,'batch_bytes_before_close':batch_bytes,'log_bytes':log_sizes,'next':'P receives; v04 role migration, checker calibration and real modeling pilot remain separate incomplete work; no new task dispatched by this receipt.'}
state={'task':'P52_INPUT_PERSISTENCE_AND_SYNC','status':'validated_bounded_entry_production_paused','decision':review['decision'],'program_checks':'four differential groups passed with source-bound independent review','visual_review':'not_applicable_no_models','user_acceptance':'not_requested_no_model_delivery','installed':True,'production_paused':True,'isolation':receipt['hard_isolation'],'source_freeze':'data/author/freeze_initial.json','review':'data/review/FINAL_REVIEW_RECEIPT.json','closeout':'data/closeout_receipt.json','cost':cost,'next':receipt['next']}
meta={'title':'资源入口窄修通过：输入异常持久拒绝与归档状态纠正','version':'v09','status':state['status'],'source_runs':['2026-10-10_1520_resource_entry_v08','2026-10-10_2255_resource_entry_plan_v52'],'primary_outputs':['reports/DELIVERY.md','reports/IMPLEMENTATION.md','reports/REVIEW.md','data/review/FINAL_REVIEW_RECEIPT.json','data/closeout_receipt.json','data/state.json'],'tags':['blender_workflow','resource_entry','bounded_validation','unknown_persistence','truthful_sync'],'global_registration':'root_on_delivery'}
for rel,value in [('data/closeout_receipt.json',receipt),('data/state.json',state),('data/registry_metadata.json',meta)]:
    with (B/rel).open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:receipt[k] for k in ('closed_at','decision','cost','batch_bytes_before_close','shared_wall_s_from_T0')},ensure_ascii=False))
