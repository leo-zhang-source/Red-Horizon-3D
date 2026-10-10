"""Freeze static inputs, code, runtime and known-control result, never execute production geometry."""
from pathlib import Path
import ast,json,hashlib,sys,importlib,platform
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def record(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}
assert not (R/'data/execution_started.json').exists()
assert not (R/'data/registration_request.json').exists(),'Registration is immutable; revisions require separate filename and P review.'
refs=json.loads((R/'data/inputs.json').read_text())
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
controls=json.loads((R/'data/static_controls.json').read_text());assert controls['status']=='passed' and controls['production_geometry_executions']==0
own={p.stem for p in (R/'scripts').glob('*.py')};stdlib_names=set()
for p in (R/'scripts').glob('*.py'):
 tree=ast.parse(p.read_text(),filename=str(p))
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):stdlib_names.update(a.name.split('.')[0] for a in n.names if a.name.split('.')[0] not in own)
  elif isinstance(n,ast.ImportFrom) and n.module and n.module.split('.')[0] not in own:stdlib_names.add(n.module.split('.')[0])
for name in sorted(stdlib_names):importlib.import_module(name)
runtime_paths={Path(sys.executable).resolve(),Path('/bin/ps')}
for module in list(sys.modules.values()):
 path=getattr(module,'__file__',None)
 if path and Path(path).is_file() and not str(Path(path).resolve()).startswith(str(R)):runtime_paths.add(Path(path).resolve())
runtime=[{'path':str(p),'absolute':True,'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(runtime_paths)]
params=json.loads((R/'data/parameters.json').read_text());schema=json.loads((R/'data/schema.json').read_text());assert params['expected_M_spec_sha256']==sha(R/'reports/EXPECTED_M_DERIVATION.md')==schema['expected_M_spec_sha256']
scope=[p for p in sorted((R/'reports').glob('*.md'))]+[R/'data'/n for n in ['parameters.json','schema.json','inputs.json','reference_manifest.json','environment.json','static_controls.json','dispatch.json']]
reg={'task':'P22_SHIELD_FINITE_EXECUTION','status':'awaiting_P_immutable_registration_and_authorization','inputs':refs,'scripts':[record(p) for p in sorted((R/'scripts').glob('*.py'))],'scope_records':[record(p) for p in scope],'runtime_dependencies':runtime,'stdlib_imports':sorted(stdlib_names),'python':{'path':sys.executable,'version':sys.version,'platform':platform.platform()},'argv':[sys.executable,str(R/'scripts/run_bounded.py')],'requested_log':str((R/'logs/10_single_numeric_execution.log').relative_to(ROOT)),'journal_timeout_seconds':1775,'P_authorization_file':str((R/'data/p_execution_authorization.json').relative_to(ROOT)),'P_authorization_required_fields':['task','registration_sha256','authorized=true'],'exclusive_marker':str((R/'data/execution_started.json').relative_to(ROOT)),'numeric_budget':1,'numeric_executions_so_far':0,'model_budget':0,'expected_M_spec_sha256':sha(R/'reports/EXPECTED_M_DERIVATION.md'),'current_limits':params['limits'],'static_controls_count':controls['count'],'production_geometry_pre_runs':0}
p=R/'data/registration_request.json';p.write_text(json.dumps(reg,indent=2)+'\n')
s=json.loads((R/'data/state.json').read_text());s.update(status='awaiting_P_registration',registration_sha256=sha(p),static_controls='21 known algebra/schema/AST controls passed; no production geometry',next='P reviews fixed complete runner then writes authorization and gives exact invocation');(R/'data/state.json').write_text(json.dumps(s,indent=2)+'\n')
print(json.dumps({'registration_sha256':sha(p),'inputs':len(refs),'scripts':len(reg['scripts']),'scope_records':len(scope),'runtime_dependencies':len(runtime),'total_refs':len(refs)+len(reg['scripts'])+len(scope)+len(runtime),'argv':reg['argv'],'numeric_executions':0,'model_budget':0},indent=2))
