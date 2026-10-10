"""Produce machine mirrors of the written proposal; no geometry access/import."""
from pathlib import Path
import json, hashlib, sys
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def write(name,value):
    p=B/'data'/name
    assert not p.exists(),name
    p.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
static=json.loads((B/'data/static_audit.json').read_text())
results=json.loads((B/'data/synthetic_results.json').read_text())
assert results['passed']==69 and results['failed']==0
write('budget_ledger.json',dict(logical_tables=static['tables'],table_count=66,
    inherited_limits='P34/data/inherited_limits.json', record_bytes=4194304,
    per_table_metadata_reserved_bytes=4194304,global_terminal_reserved_bytes=4194304,
    all_table_metadata_plus_global_reserved_bytes=281018368,
    remaining_shared_row_and_scratch_budget_bytes=1866465280,
    independent_demand_sum_bytes=107545641353216,allowed_total_bytes=2147483648,
    interpretation='Independent conservative maxima, not simultaneously reachable geometry; no completion guarantee',
    geometry_errors_m={'geometry':'1/50000','storage':'1/12500','total':'1/10000','Eeval':None},
    pair_tree_calls=static['pair_tree_calls']))
write('schema.json',dict(version='EP1_proposal',normative_reports=['reports/SCHEMA.md','reports/BUDGET.md','reports/STATE_PROTOCOL.md'],
    production_implementation=False,canonical_json=dict(ensure_ascii=True,sort_keys=True,separators=[',',':'],allow_nan=False,line_terminator='LF',duplicate_keys='reject'),
    descriptor_keys=['version','logical_table','registration_sha256','schema_sha256','binding'],
    binding_keys=['authoritative_inputs','input_path','input_sha256','json_pointer','status'],
    row_keys=['seq','scope','meta','previous','payload','sha256'],
    row_sha_excludes=['sha256'],seq='1-based strictly increasing per logical table',
    scope='SHA256 of complete immutable scope descriptor; fixture uses symbolic scope.1 only',
    payload='All old fields except exactly five lifted constants, unchanged decoded values and array order',
    rational={'tag':'$q','values':['signed numerator decimal','positive denominator decimal'],'each_bits':2048,'reduced':True},
    float64={'tag':'$f64','value':'float.hex preserving binary64 and negative zero'},
    tree_fields_preserved=['id','left','right','kind','children','axis','left_box','right_box','evidence'],
    tree_classes=['split_left','split_right','self_diagonal_or_reversed','excluded','tested'],
    table_seal_required=['descriptor_sha256','scope_catalog_sha256','file_sha256','complete_rows','committed_bytes','last_row_sha256','scope_completion','frontier_status'],
    bans=['truncation','sampling','drop_derivation','hash_only_left_right','shard_budget_reset','automatic_retry']))
groups={
 'tree_and_witness':['tree','child','left','right','split','leaf','witness','frontier'],
 'binding_and_encoding':['meta','descriptor','row_','legacy','binding','json','fraction','rational','integer','string','array','nonfinite','tag'],
 'capacity_and_partial_writes':['budget','capacity','reservation','partial','table','count_limit','tail'],
 'state_and_clock':['terminal','receipt','marker','cache','clock','pid']}
matrix=[]
for r in results['checks']:
    matches=[g for g,words in groups.items() if any(w in r['name'] for w in words)]
    matrix.append(dict(name=r['name'],passed=r['passed'],groups=matches or ['other'],
       mode='synthetic_literal_or_small_file',production_mathematical_evidence=False))
write('validation_matrix.json',dict(checks=matrix,passed=69,failed=0,
    static_proofs=['factor_expand_inverse','per_class_counts_from_source_text','record_grammar_capacity','full_binary_product_partition_induction','fail_closed_state_transition'],
    untested_production=['scope_catalog_adapter','all_66_table_schema_adapters','exact_geometric_leaf_predicates','iterative_bounded_serializer','actual_3_process_supervision','fsync_crash_faults','PID_reuse_or_escape','true_full_table_capacity'],
    scope='Synthetic 69 pass is not production mathematics or production readiness'))
write('scene_manifest.json',dict(model_objects=[],new_geometry=0,
    protected_sources=static['refs'],protected_production_scripts=static['inspected_source_refs'],
    reads='Only listed documents/manifests/source text; no referenced production geometry was opened',
    edits='B53 only, journal append and P messaging',visual='not_applicable'))
write('state.json',dict(task='P34_EVIDENCE_PROTOCOL_REVISION',B='01a11a29-9f49-7192-bd0a-cb0fe370a73c',
    project_stage_ref='P34 TASK_CONTRACT',method_stage=['M1','M2'],status='proposal_complete_pending_P_C_A',
    synthetic_attempts=2,fixture_corrections=1,synthetic_passed=69,
    production_numeric=0,prior_B48_used=1,prior_B41_used=1,new_production_budget=0,
    model=0,Blender=0,render=0,C_review='pending',A_review='pending',user_acceptance='not_requested_this_protocol_stage',
    program_checks='static and synthetic only',visual='not_applicable',
    old_evidence='read_only',future_completion_guaranteed=False,
    next_action='P verify fixed handoff -> C protocol inspectability -> A decide future scope; no production autorun'))
write('registry_metadata.json',dict(run_id=B.name,title='B53 evidence and supervision protocol proposal with isolated synthetic controls',
    status='pending_review',version='v53',source_runs=['2026-10-08_2118_bridge_coherent_numeric_v48','2026-10-08_2233_evidence_protocol_revision_plan_v34'],
    primary_outputs=['reports/PROPOSAL.md','reports/SCHEMA.md','reports/BUDGET.md','reports/STATE_PROTOCOL.md','reports/VALIDATION.md','data/fixed_handoff.json'],
    tags=['mantis_lux','protocol_proposal','static','synthetic_only','no_production','pending_C']))
# Capture the specific authorization scope, not a moving entire shared control file.
control=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
def find(x):
    if isinstance(x,dict):
        if 'P34_EVIDENCE_PROTOCOL_REVISION' in x:return x['P34_EVIDENCE_PROTOCOL_REVISION']
        for v in x.values():
            r=find(v)
            if r is not None:return r
    return None
scope=find(control); assert scope and scope['new_production_numeric_budget']==0
write('control_scope_snapshot.json',dict(task_scope=scope,not_execution_authorization=True,
    source='config/blender_workflow_control.json',meaning='read-only scope snapshot, shared file remains P-owned and mutable'))
write('environment.json',dict(executable=sys.executable,python=sys.version,
    executable_sha256=hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
    dependencies='standard library only',production_runtime='unchanged macOS CPython3.9.6',
    renderer='not_used',Blender='not_started',hardware='not probed; no rendering/model task',
    clock_semantics='only owner-process durations; no cross-process epoch subtraction'))
print(json.dumps(dict(prepared=True,tables=66,synthetic_passed=69,production_numeric=0)))
