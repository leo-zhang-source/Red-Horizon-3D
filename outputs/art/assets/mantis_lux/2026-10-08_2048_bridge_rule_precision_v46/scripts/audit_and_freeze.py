"""Static file/schema audit and immutable packet creation only."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
BATCH = Path(__file__).resolve().parents[1]
DATA = BATCH / 'data'
def read(p):
    return json.loads(p.read_text())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name, data):
    (DATA / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
def ref(p):
    return {'path':str(p.relative_to(ROOT)),'sha256':digest(p),'bytes':p.stat().st_size}

inputs = read(DATA / 'inputs.json')['references']
assert len({r['path'] for r in inputs}) == len(inputs)
for r in inputs:
    assert digest(ROOT / r['path']) == r['sha256'], r['path']
json_files = sorted(DATA.glob('*.json'))
for p in json_files:
    read(p)
scripts = sorted((BATCH / 'scripts').glob('*.py'))
allowed = {'pathlib','ast','hashlib','json'}
for p in scripts:
    tree = ast.parse(p.read_text(), filename=str(p))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(n.name in allowed for n in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.module in allowed
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {'eval','exec','__import__','compile'}
s = read(DATA / 'evidence_schema.json')
assert s['mode'] == 'definition_only'
assert len(s['tables']) == 13
assert len(s['role_definitions']) == 15
assert len({r['surface_role'] for r in s['role_definitions']}) == 15
assert all(v == 0 for v in s['current_budget'].values())
assert all(v['records'] is None for v in s['tables'].values())
assert all(len(v['required']) == len(set(v['required'])) and v['invariants'] for v in s['tables'].values())
assert s['frozen_selection']['ear_key'] == ['b.node_key','a.node_key','c.node_key','b.occurrence_key','a.occurrence_key','c.occurrence_key']
assert s['frozen_selection']['corner_pairs'] == [['r00','L0'],['r10','L1'],['r11','L2'],['r01','L3']]
assert s['side_chain_alignment']['Z_equality_required'] is False
assert s['candidate_scope']['candidate_selection_replaced'] == 'whole_L_and_bridge_plate_interface'
assert s['error_limits_m'] == {'geometry':'1/50000','storage64_plus_32':'1/12500','total':'1/10000','Eeval':None}
assert not s['authority']['current_production_authorized']
assert s['authority']['semantic_decision'] == 'conditionally_approved'
expected = ['FULL_RULE_SPEC.md','ROLE_AND_ERROR_LEDGER.md','EVIDENCE_SCHEMA_AND_PSEUDOCODE.md','C_RESPONSE.md','CHANGE_AND_AUTHORITY.md','SPEC.md','PLAN.md']
assert all((BATCH / 'reports' / n).is_file() for n in expected)
assert not any(p.suffix in {'.blend','.glb','.fbx','.png','.exr'} for p in BATCH.rglob('*') if p.is_file())
state = read(DATA / 'state.json')
assert all(v == 0 for v in state['executions'].values())
assert state['prior_B41_used'] == 1 and not state['prior_budget_reset']
state['programmatic_static_check'] = 'passed_file_hash_JSON_AST_schema_only'
save('state.json', state)
audit = {'status':'passed','scope':'file_hash_JSON_AST_definition_structure_only','input_references':len(inputs),'schema_tables':len(s['tables']),'role_types':15,'parsed_JSON_files':len(json_files),'parsed_scripts':len(scripts),'reports':len(expected),'geometry_computed':False,'production_outputs_created':False,'four_rule_definitions_present':True,'A_decision_bound':True,'C_independent_precision_review':'pending','geometry_feasibility':'unverified'}
save('static_audit.json', audit)
files = []
for p in sorted(BATCH.rglob('*')):
    if not p.is_file() or p.name == 'fixed_handoff.json':
        continue
    if p.parent.name == 'logs' and p.name != '01_static_metadata.log':
        continue
    assert p.suffix not in {'.pyc'}
    files.append(ref(p))
packet = {'task':state['task'],'role':'B_SURFACE','status':'fixed_definition_only_pending_C_precision_review_via_P','A_semantic_decision':'conditionally_approved','P_production_registration':'not_issued','numeric_executions':0,'model_executions':0,'blender_executions':0,'render_executions':0,'old_B41_used':1,'old_budget_reset':False,'main_rule':'reports/FULL_RULE_SPEC.md','schema':'data/evidence_schema.json','files':files,'inputs':inputs,'independent_review_pending':True,'full_geometry_feasibility':'unverified'}
save('fixed_handoff.json', packet)
print(json.dumps({'status':'static_passed','files':len(files),'inputs':len(inputs),'total_references':len(files)+len(inputs),'fixed_handoff_sha256':digest(DATA / 'fixed_handoff.json'),'geometry_computed':False}))
