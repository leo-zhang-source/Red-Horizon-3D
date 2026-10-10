"""Read-only final refs, AST map correspondence, exact five-key schema and budget audit."""
from pathlib import Path
import json,hashlib,ast
B=Path(__file__).resolve().parents[1];ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for v in iter(lambda:f.read(1048576),b''):h.update(v)
 return h.hexdigest()
packet=json.loads((B/'data/fixed_handoff.json').read_text());seen=set()
for r in packet['files']+packet['external_inputs']:
 assert r['path'] not in seen;seen.add(r['path']);p=Path(r['path']) if r.get('absolute') else ROOT/r['path']
 assert sha(p)==r['sha256'],r['path']
tree=ast.parse((B/'scripts/build_contract.py').read_text())
M=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='M' for t in n.targets))
mapping=json.loads((B/'data/reference_map_66.json').read_text());assert len(M)==len(mapping['tables'])==66
for t in mapping['tables']:
 actual=';'.join(r['pointer']+'='+r['namespace']+':'+r['shape'] for r in t['reference_fields'])
 assert actual==M[t['table']],t['table']
assert sum(len(t['sites']) for t in mapping['tables'])==79
schema=json.loads((B/'data/schema.json').read_text())
assert schema['unsigned_keys']==['seq','scope','meta','previous','payload'] and len(schema['all_stages'])==29
bud=json.loads((B/'data/budget_impact.json').read_text());R=4194304
for t in bud['logical_tables']:
 n=t['maximum_records'];assert t['total_independent_demand']==R+n*R+3*R*(n*R+R)
assert bud['main_plus_sidecar_independent_demand']==107545641353216
assert bud['including_indexes_independent_demand']==sum(t['total_independent_demand'] for t in bud['logical_tables'])
tests=json.loads((B/'data/literal_results.json').read_text());assert len(tests['checks'])==tests['passed']==99 and tests['failed']==0
assert tests['production_files_opened']==tests['production_imports']==[]
assert all(packet[k]==0 for k in ['production_numeric','model','Blender','render'])
assert sha(B/'scripts/build_contract_initial.py')==json.loads((B/'data/01_resource.json').read_text())['script_sha256']
assert sum(p.stat().st_size for p in (B/'data/synthetic').rglob('*') if p.is_file())<=64*1024**2
for p in (B/'scripts').glob('*.py'):ast.parse(p.read_text())
print(json.dumps(dict(verified_unique_references=len(seen),fixed_handoff_sha256=sha(B/'data/fixed_handoff.json'),tables=66,emit_sites=79,literal_passed=99,production_numeric=0,status='definition_proposal_pending_P_C')))
