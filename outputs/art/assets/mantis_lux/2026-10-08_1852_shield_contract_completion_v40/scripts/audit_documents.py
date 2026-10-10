"""Independent static document/metadata audit; no geometry execution."""
from pathlib import Path
import ast,json,hashlib
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
refs=json.loads((R/'data/inputs.json').read_text())
assert len(refs)==106 and len({x['path'] for x in refs})==106
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
required=['SPEC.md','PLAN.md','IMPLEMENTATION_CONTRACT_DRAFT.md','C_RESPONSE.md','EVIDENCE_SCHEMA_DRAFT.md']
for n in required:assert len((R/'reports'/n).read_text())>100,n
parsed=[]
for p in sorted((R/'data').glob('*.json')):
 json.loads(p.read_text());parsed.append(p.name)
imports=[]
for p in sorted((R/'scripts').glob('*.py')):
 a=ast.parse(p.read_text(),filename=str(p))
 for n in ast.walk(a):
  if isinstance(n,ast.Import):imports.extend(v.name for v in n.names)
  if isinstance(n,ast.ImportFrom):imports.append(n.module)
assert set(imports)<= {'pathlib','ast','json','hashlib','collections','sys'},imports
schema=json.loads((R/'data/evidence_schema_draft.json').read_text())
assert schema['status']=='planned_spec_only_pending_C_A' and not schema['contains_actual_geometry_records']
assert len(schema['tables'])==22
assert set(schema['verification_order'])==set(schema['tables'])
for n,t in schema['tables'].items():assert t['fields'] and t['invariants'],n
s=json.loads((R/'data/state.json').read_text())
for k in ['numeric_execution_count_this_task','numeric_execution_budget','model_execution_count_this_task','model_budget']:assert s[k]==0,k
assert not s['technical_rules_active'] and not s['new_geometry_algorithm_implemented'] and not s['new_geometric_measurements']
m=json.loads((R/'data/reference_manifest.json').read_text());assert m['inputs']==refs and not m['scene_changes']
f=json.loads((R/'data/saved_contract_facts.json').read_text())
assert len(f['parts'])==4 and sum(p['source_piece_count'] for p in f['parts'])==87
assert [len(p['foot_ids']) for p in f['parts']]==[4,4,2,2]
assert f['bridge_surface_count']==1840 and sum(f['bridge_boundary_segments'].values())==18
all_files=[str(p.relative_to(R)) for p in R.rglob('*') if p.is_file()]
for p in all_files:assert Path(p).suffix in {'.py','.json','.log','.md'},p
for n in ['SPEC.md','IMPLEMENTATION_CONTRACT_DRAFT.md']:assert '106' in (R/'reports'/n).read_text()
checks={'status':'static_metadata_checks_passed','fixed_input_hashes_checked':len(refs),'input_mismatches':0,'required_reports':required,'schema_tables':len(schema['tables']),'json_parsed':parsed,'script_imports':sorted(set(imports)),'new_geometry_execution':False,'numeric_executions':0,'model_executions':0,'rules_activated':False,'C_review':'pending','A_decision':'pending','limits':'Only static metadata and syntactic consistency checked; technical correctness and feasibility are not proven.'}
(R/'data/static_audit.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
