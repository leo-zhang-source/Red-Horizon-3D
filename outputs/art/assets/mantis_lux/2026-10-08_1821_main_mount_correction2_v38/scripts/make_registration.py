from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from blender_workflow_guard import command_hash
D=json.loads((RUN/'data/dispatch.json').read_text());cfg=json.loads((ROOT/'config/blender_workflow_control.json').read_text());A=cfg['planning_assignments'][D['assignment']]
print('ASSIGNMENT',A)
def ref(p):
 p=Path(p);return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for s in (RUN/'scripts').glob('*.py'):ast.parse(s.read_text())
# Copy assignment values literally; no writing shared control.
if A is None:
 for v in cfg.values():
  if isinstance(v,dict) and 'assignments' in v and D['assignment'] in v['assignments']:A=v['assignments'][D['assignment']]
assert A
argv=['/Applications/Blender.app/Contents/MacOS/Blender','-b',D['input_model']['path'],'--python-exit-code','1','--python',str((RUN/'scripts/build_candidate.py').relative_to(ROOT))]
inputs=D['inputs']+[D['contract'],D['module_manifest']]+[ref(RUN/p) for p in ['data/dispatch.json','data/internal_joint_scope.json','reports/SPEC.md','reports/PLAN.md','scripts/build_candidate.py','scripts/scene_records.py','scripts/extract_check.py']]
task={'operation':'module','role':'B','thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','scope_revision':cfg['scope_revision'],'authorization_id':cfg['authorization']['id'],'writes_model':True,'write_scope':'isolated_module','task_evidence':ref(RUN/'reports/SPEC.md'),'planning_assignment_id':D['assignment'],'planning_contract':D['contract'],'design_contract':A['design_contract'],'design_references':[x for x in D['inputs'] if x in cfg['approved_design_references']],'visual_acceptance':['B34 low broad seat, visible cantilever, unchanged9optics; original full7views','Finite A1819 upperframe overhang only; full internal and continuous motion checks','No visual/C/acceptance inheritance from numeric input'],'inputs':inputs,'commands_sha256':[command_hash(argv)]}
out={'task_id':'B38_BUILD_CORRECTION2','task':task,'argv':argv,'prepared_independent_extraction':ref(RUN/'scripts/extract_check.py'),'note':'Extraction invocation registered separately after candidate hash exists. Build exactly once; no repair.'};(RUN/'data/registration_build.json').write_text(json.dumps(out,indent=2));print('REQUEST',ref(RUN/'data/registration_build.json'))
