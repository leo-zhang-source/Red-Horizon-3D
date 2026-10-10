"""Read-only handoff rehash and proposal-specific invariant checks."""
from pathlib import Path
import json,hashlib,ast
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for v in iter(lambda:f.read(1048576),b''):h.update(v)
    return h.hexdigest()
packet=json.loads((B/'data/fixed_handoff.json').read_text())
seen=set()
for r in packet['files']+packet['external_inputs']:
    assert r['path'] not in seen;seen.add(r['path'])
    p=Path(r['path']) if r.get('absolute') else ROOT/r['path']
    assert sha(p)==r['sha256'],r['path']
budget=json.loads((B/'data/budget_ledger.json').read_text())
assert len(budget['logical_tables'])==66
assert sum(r['independent_maximum_demand_bytes'] for r in budget['logical_tables'])==budget['independent_demand_sum_bytes']
assert 67*4194304==budget['all_table_metadata_plus_global_reserved_bytes']
assert 2147483648-67*4194304==budget['remaining_shared_row_and_scratch_budget_bytes']
schema=json.loads((B/'data/schema.json').read_text())
assert len(schema['binding_keys'])==5 and 'left' in schema['tree_fields_preserved'] and 'right' in schema['tree_fields_preserved']
state=json.loads((B/'data/state.json').read_text())
assert all(state[k]==0 for k in ['production_numeric','new_production_budget','model','Blender','render'])
results=json.loads((B/'data/synthetic_results.json').read_text())
assert results['passed']==len(results['checks'])==69 and results['failed']==0
assert not results['production_files_opened'] and not results['production_imports']
for p in (B/'scripts').glob('*.py'):ast.parse(p.read_text())
assert not any(p.suffix in {'.blend','.glb','.fbx'} for p in B.rglob('*'))
print(json.dumps(dict(verified_unique_references=len(seen),fixed_handoff_sha256=sha(B/'data/fixed_handoff.json'),
    synthetic_passed=69,logical_tables=66,production_numeric=0,model=0,Blender=0,render=0,status='proposal_only_pending_P_C_A')))
