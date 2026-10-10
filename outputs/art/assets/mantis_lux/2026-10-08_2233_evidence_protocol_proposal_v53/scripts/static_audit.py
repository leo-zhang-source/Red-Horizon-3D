"""Hash the twenty declared documents; parse source text, never import production."""
from pathlib import Path
import ast, hashlib, json, math
B = Path(__file__).resolve().parents[1]
ROOT = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
P = ROOT / 'outputs/knowledge/blender_workflow/2026-10-08_2233_evidence_protocol_revision_plan_v34'
OLD = ROOT / 'outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48/workfiles/registration_r2/scripts'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
dispatch = json.loads((B / 'data/dispatch.json').read_text())
refs = dispatch['inputs'] + [dispatch['contract']]
refs += [{'path': str((P/'data/inherited_limits.json').relative_to(ROOT)), 'sha256': sha(P/'data/inherited_limits.json')}]
assert len(dispatch['inputs']) == 20
for r in refs: assert sha(ROOT/r['path']) == r['sha256'], r['path']
tables = {}; dynamic = []; calls = []; source_refs = []
for name in ['evidence.py','exact_math.py','atlas.py','planar.py','qualify.py','represent.py','check_representation.py','coherent_bridge.py','check_coherent.py','check_fields.py','worker.py','run_bounded.py','completion_gates.py']:
    p = OLD/name; source = p.read_text(); tree = ast.parse(source)
    source_refs.append(dict(path=str(p.relative_to(ROOT)), sha256=sha(p)))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call): continue
        if isinstance(node.func, ast.Attribute) and node.func.attr == 'emit' and node.args:
            item = {'script':name,'line':node.lineno, 'expression': ast.get_source_segment(source,node)}
            if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                tables.setdefault(node.args[0].value, []).append(item)
            else: dynamic.append(item)
        if isinstance(node.func, ast.Name) and node.func.id == 'pair_tree':
            calls.append({'script':name,'line':node.lineno,'expression':ast.get_source_segment(source,node)})
assert not dynamic, dynamic
R = 4194304; M = 4194304; F = 268435456; T = 2147483648
ledger=[]
for name, locations in sorted(tables.items()):
    # This follows the frozen Evidence.emit rule, not a new global pool.
    count = 2000000 if 'pair' in name else 200000
    if name == 'finite_vertices': count = 15000
    if name == 'finite_faces': count = 20000
    if name == 'parameter_chart': count = 2
    if name == 'side_chain': count = 18
    if name == 'bridge_plane_audit': count = 1840
    if name == 'original_sources': count = 3863
    if name == 'source_sheet_connectivity' or name == 'expected_M' or name == 'role_inventory_result': count = 1
    if name == 'declared_sources': count = 87
    ledger.append(dict(table=name, maximum_rows=count, per_record_bytes=R,
                       descriptor_and_seal_reserve_bytes=M,
                       independent_maximum_demand_bytes=M+count*R,
                       allowed_logical_table_bytes=F,
                       needs_resource_stop_possible=M+count*R>F,
                       locations=locations))
data=dict(mode='static_text_only_no_production_import', verified_fixed_inputs=len(refs),
          refs=refs, inspected_source_refs=source_refs, tables=ledger, pair_tree_calls=calls,
          table_count=len(ledger), fraction_bits=2048, decimal_digits=617,
          exact_rational_token_conservative_bytes=1280,
          payload_bytes_available=F-M, full_max_size_rows_per_table=(F-M)//R,
          aggregate_independent_demand_bytes=sum(t['independent_maximum_demand_bytes'] for t in ledger),
          allowed_total_bytes=T, global_terminal_reserve=M,
          production_numeric=0, model=0, Blender=0, render=0)
(B/'data/static_audit.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({k:data[k] for k in ['verified_fixed_inputs','table_count','full_max_size_rows_per_table','aggregate_independent_demand_bytes','production_numeric']}))
