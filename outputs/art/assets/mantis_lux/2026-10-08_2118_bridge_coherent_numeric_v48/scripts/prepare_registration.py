"""Freeze only code/files/runtime/argv. No production geometry import or execution."""
from pathlib import Path
import ast,json,hashlib,sys,importlib,platform
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').is_file())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def record(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 assert not (R/'data/execution_started.json').exists()
 assert not (R/'data/registration_request.json').exists(),'Frozen request cannot be overwritten.'
 refs=json.loads((R/'data/inputs.json').read_text())
 for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
 controls=json.loads((R/'data/static_controls.json').read_text());assert controls['status']=='passed' and controls['production_geometry_executions']==controls['production_inputs_read']==0
 own={p.stem for p in (R/'scripts').glob('*.py')};stdlib_names=set()
 for p in (R/'scripts').glob('*.py'):
  tree=ast.parse(p.read_text(),filename=str(p))
  for n in ast.walk(tree):
   if isinstance(n,ast.Import):stdlib_names.update(a.name.split('.')[0] for a in n.names if a.name.split('.')[0] not in own)
   elif isinstance(n,ast.ImportFrom) and n.module and n.module.split('.')[0] not in own:stdlib_names.add(n.module.split('.')[0])
 for name in sorted(stdlib_names):importlib.import_module(name)
 platform_string=platform.platform()
 runtime_paths={Path(sys.executable).resolve(),Path('/bin/ps')}
 for module in list(sys.modules.values()):
  path=getattr(module,'__file__',None)
  if path and Path(path).is_file() and not str(Path(path).resolve()).startswith(str(R)):runtime_paths.add(Path(path).resolve())
 runtime=[{'path':str(p),'absolute':True,'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(runtime_paths)]
 params=json.loads((R/'data/parameters.json').read_text());schema=json.loads((R/'data/schema.json').read_text());assert params['expected_M_spec_sha256']==sha(R/'reports/EXPECTED_M_DERIVATION.md')==schema['expected_M_spec_sha256']
 scope=sorted((R/'reports').glob('*.md'))+[R/'data'/n for n in ['parameters.json','schema.json','inputs.json','reference_manifest.json','environment.json','static_controls.json','dispatch.json','historical_runtime_bindings.json']]
 reg={'task':'P29_BRIDGE_COHERENT_NUMERIC','status':'awaiting_P_full_code_review_registration_and_authorization','inputs':refs,'scripts':[record(p) for p in sorted((R/'scripts').glob('*.py'))],'scope_records':[record(p) for p in scope],'runtime_dependencies':runtime,'stdlib_imports':sorted(stdlib_names),'python':{'path':sys.executable,'version':sys.version,'platform':platform_string},'argv':[sys.executable,'-B',str(R/'scripts/run_bounded.py')],'worker_argv':[sys.executable,'-B',str(R/'scripts/worker.py')],'requested_log':str((R/'logs/10_single_numeric_execution.log').relative_to(ROOT)),'journal_timeout_seconds':1775,'P_authorization_file':str((R/'data/p_execution_authorization.json').relative_to(ROOT)),'P_authorization_required_fields':['task=P29_BRIDGE_COHERENT_NUMERIC','registration_sha256','authorized=true'],'exclusive_marker':str((R/'data/execution_started.json').relative_to(ROOT)),'numeric_budget':1,'numeric_executions_so_far':0,'model_budget':0,'Blender_budget':0,'render_budget':0,'old_B41_used':1,'old_budget_reset':False,'expected_M_spec_sha256':sha(R/'reports/EXPECTED_M_DERIVATION.md'),'current_limits':params['limits'],'static_controls_count':controls['count'],'production_geometry_pre_runs':0,'method':'coherent_bridge_region_retriangulation_v1','retry':False}
 p=R/'data/registration_request.json';p.write_text(json.dumps(reg,indent=2)+'\n')
 s=json.loads((R/'data/state.json').read_text());s.update(status='awaiting_P_code_review_registration',registration_sha256=sha(p),static_controls=controls['count'],next='P reviews fixed full implementation and grants exact sole invocation after heavy slot release');(R/'data/state.json').write_text(json.dumps(s,indent=2)+'\n')
 print(json.dumps({'registration_sha256':sha(p),'inputs':len(refs),'scripts':len(reg['scripts']),'scope_records':len(scope),'runtime_dependencies':len(runtime),'total_refs':len(refs)+len(reg['scripts'])+len(scope)+len(runtime),'argv':reg['argv'],'worker_argv':reg['worker_argv'],'numeric_executions':0,'model_budget':0},indent=2))
if __name__=='__main__':main()
