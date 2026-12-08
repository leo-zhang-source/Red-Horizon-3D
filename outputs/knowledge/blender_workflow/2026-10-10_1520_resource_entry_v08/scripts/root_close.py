"""Bind the independent failed decision and exact restoration; no new trial."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, time

started = time.monotonic()
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
B = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads(p.read_text())
review_path = B / 'data/review/FINAL_REVIEW_RECEIPT.json'
assert sha(review_path) == 'f32ec7d2201810db6b007dd97a552f9ada5de33cb84b931230e6db70f0c338ad'
review = load(review_path)
assert review['decision'] == 'FAIL_INCOMPLETE_STATIC_INPUT_PERSISTENCE'
assert review['accepted_for_integration'] is False
assert sha(B / 'reports/REVIEW.md') == review['report_sha256']
assert sha(B / 'data/review/close_audit.json') == review['close_audit_sha256']
audit = load(B / 'data/review/close_audit.json')
assert audit['metadata_audit_passed'] and audit['remaining_owned_processes'] == []
for item in audit['protected_baselines'] + audit['protected_inputs']:
    assert sha(ROOT / item['path']) == item['expected_sha256'], item['path']
freeze = load(B / 'data/author/freeze_initial.json')
assert sha(B / 'data/author/freeze_initial.json') == review['author_freeze_sha256']
for name, digest in review['source_hashes'].items():
    assert sha(ROOT / freeze['source_paths'][name]) == digest
for name, digest in review['dependency_hashes'].items():
    assert sha(ROOT / name) == digest
for group in review['executed_group_results']:
    assert sha(B / 'data/review' / group['name'] / 'result.json') == group['result_sha256']
    assert group['remaining_owned_groups'] == [] and group['observer_joined']
assert sha(B / 'data/root/final_rollback_receipt.json') == review['root_safety_rollback_sha256']
assert sha(B / 'data/root/journal/operations/0756dab1cd99486e8de593846b7e14a4.json') == review['root_safety_rollback_operation_sha256']
audit_op = review['close_audit_operation']
paths = list((B / 'data/review').glob('**/operations/' + audit_op['id'] + '.json'))
assert len(paths) == 1 and sha(paths[0]) == audit_op['sha256']
op = load(paths[0]); assert op['status'] == 'completed' and op['confirmed'] and op['exitcode'] == 0
assert sha(B / 'data/author/final_receipt.json') == '33764f39a2bcee8fa7652ac816d3b1b79fc1a40c6a8fa1957e7deed31ca52008'
assert not (ROOT / 'tools/resource_runtime.py').exists()
assert sha(B / 'backups/resource_runtime.final_rollback.py') == review['source_hashes']['resource_runtime.py']
base = ROOT / 'config/resource_runtime'
assert sha(base / 'ledger.json') == review['canonical_ledger_sha256']
assert load(base / 'ledger.json')['operations'] == {}
assert not list((base / 'denials').iterdir()) and not list((base / 'stopping').iterdir())
control = load(ROOT / 'config/blender_workflow_control.json')
assert control['project_phase'] == 'user_paused' and control['user_pause']['active'] is True
assert len(control['tasks']) == 102
log_sizes = {str(p.relative_to(B)): p.stat().st_size for p in (B / 'logs').rglob('*.log')}
assert max(log_sizes.values()) <= 1048576
batch_bytes = sum(p.stat().st_size for p in B.rglob('*') if p.is_file())
assert batch_bytes < 8388608
now = datetime.now(timezone.utc)
activation = load(B / 'data/root/activation.json')
assert now < datetime.fromisoformat(activation['hard_stop'])
receipt = {
    'closed_at': now.isoformat(), 'decision': review['decision'],
    'signed_review_sha256': sha(review_path), 'review_report_sha256': review['report_sha256'],
    'author_receipt_sha256': sha(B / 'data/author/final_receipt.json'),
    'restoration_receipt_sha256': review['root_safety_rollback_sha256'],
    'formal_journal_restored': True, 'control_restored': True, 'canonical_evidence_preserved': True,
    'production_paused': True, 'model_operations': 0, 'isolation': 'deferred_by_user_not_passed',
    'candidate_initial_versions': 1, 'candidate_code_corrections': 0,
    'sole_tool_correction_used': 1, 'executed_groups': [1, 2, 3, 4], 'unrun_groups': [5, 6],
    'static_failure_not_dynamically_reproduced': True, 'original_observer_failure_preserved': True,
    'cost': review['cost'], 'review_metadata_seconds': review['metadata_maintenance_inner_s'],
    'preT0_preparation_seconds': activation['pre_T0_preparation_wall_seconds'],
    'root_shared_wall_seconds_from_T0': (now - datetime.fromisoformat(activation['T0'])).total_seconds(),
    'root_install_metadata_seconds': load(B / 'data/root/install_receipt.json')['elapsed_s'],
    'root_rollback_metadata_seconds': load(B / 'data/root/final_rollback_receipt.json')['elapsed_s'],
    'overlapping_times_not_added': True, 'batch_bytes_before_root_close': batch_bytes,
    'log_bytes': log_sizes, 'root_metadata_elapsed_seconds': time.monotonic() - started,
    'next': 'P must select and bind a limited input-persistence repair before any new attempt; no task dispatched.'
}
for rel, data in [('data/closeout_receipt.json', receipt), ('data/state.json', {
    'task': 'P51_REAL_JOURNAL_ENTRY_INTEGRATION',
    'status': 'closed_failed_incomplete_rolled_back', 'decision': receipt['decision'],
    'program_checks': 'groups1_to4_partial_evidence; groups5_to6_not_run',
    'visual_review': 'not_applicable_no_models', 'user_acceptance': 'not_requested_no_delivery',
    'installed': False, 'production_paused': True, 'isolation': receipt['isolation'],
    'source_freeze': 'data/author/freeze_initial.json', 'review': 'data/review/FINAL_REVIEW_RECEIPT.json',
    'closeout': 'data/closeout_receipt.json', 'cost': receipt['cost'],
    'failure': review['reason'], 'next': receipt['next']
}), ('data/registry_metadata.json', {
    'title': '真实资源执行入口试验：输入异常持久拒绝未满足，已回滚',
    'version': 'v08', 'status': 'closed_failed_incomplete_rolled_back',
    'source_runs': ['2026-10-10_1502_resource_validation_v07', '2026-10-10_1520_resource_entry_plan_v51'],
    'primary_outputs': ['reports/DELIVERY.md', 'reports/IMPLEMENTATION.md', 'reports/REVIEW.md',
                        'data/review/FINAL_REVIEW_RECEIPT.json', 'data/closeout_receipt.json', 'data/state.json'],
    'tags': ['blender_workflow', 'resource_entry', 'bounded_failure', 'rollback'],
    'global_registration': 'root_on_delivery'
})]:
    with (B / rel).open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=2); f.write('\n')
print(json.dumps({k: receipt[k] for k in ['closed_at', 'decision', 'cost', 'root_shared_wall_seconds_from_T0', 'root_metadata_elapsed_seconds']}, ensure_ascii=False))
