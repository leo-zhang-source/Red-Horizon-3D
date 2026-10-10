"""Static metadata/AST and simple known algebra only; no candidate pose calculation."""
from pathlib import Path
import json,hashlib,ast,sys,math
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
 with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
D=json.loads((RUN/'data/dispatch.json').read_text());refs={}
def add(q):
 p=ROOT/q['path'];assert sha(p)==q['sha256'],q['path'];refs[q['path']]=q
for q in D['inputs']+[D['contract'],D['A_readonly_decision']]:add(q)
packet=json.loads((B38/'data/fixed_handoff.json').read_text())
for q in packet['files']+packet['inputs']:add(q)
asts={}
for p in sorted((RUN/'scripts').glob('*.py')):
 a=ast.parse(p.read_text());asts[p.name]=len(list(ast.walk(a)));add(ref(p))
 if p.name=='validate_local_pose.py':
  for n in ast.walk(a):
   if isinstance(n,ast.Call):
    name=ast.unparse(n.func);assert 'save' not in name and 'bpy.ops' not in name,name
   if isinstance(n,(ast.Assign,ast.AugAssign,ast.AnnAssign)):
    targets=n.targets if isinstance(n,ast.Assign) else [n.target]
    for t in targets:
     if isinstance(t,ast.Attribute):assert t.attr=='rotation_euler' or ast.unparse(t)=='sys.dont_write_bytecode',ast.unparse(t)
for p in sorted((RUN/'reports').glob('*.md')):add(ref(p))
for p in [RUN/'data/dispatch.json',ROOT/'tools/blender_workflow_guard.py',ROOT/'tools/project_journal.py']:add(ref(p))
sys.path.insert(0,str(RUN/'scripts'));from ideal_reference import transform,apply,metric
# Pure known non-candidate toy points and pivot invariants. Never real mesh simulation.
tests=[]
def ck(n,v):assert v,n;tests.append(n)
ck('fixed identity',transform([1,2,3],25,20,'fixed')==[1,2,3])
ck('zero yaw identity',transform([1,2,3],0,0,'yaw')==[1,2,3])
ck('yaw pivot invariant',transform([0,-789,84.5],25,0,'yaw')==[0,-789,84.5])
ck('pitch pivot invariant at zero yaw',transform([0,-752,116],0,20,'pitch')==[0,-752,116])
ck('positive yaw right hand',max(abs(a-b) for a,b in zip(transform([1,-789,84.5],90,0,'yaw'),[0,-788,84.5]))<1e-12)
ck('negative pitch lifts forward -Y',max(abs(a-b) for a,b in zip(transform([0,-753,116],0,90,'pitch'),[0,-752,117]))<1e-12)
ck('component vs distance distinction',metric([[3.,4.,0.]])['max_coordinate_m']==4 and metric([[3.,4.,0.]])['max_distance_m']==5)
write('static_audit.json',{'AST_parsed':asts,'simple_algebra_controls':tests,'fixed_input_count':len(refs),'candidate_pose_or_Blender_run':False,'model_attempts':0})
base=json.loads((B38/'data/registration_extract_r3.json').read_text())['task'];task=dict(base);task.update(task_evidence=ref(RUN/'reports/METHOD.md'),planning_assignment_id=D['assignment'],planning_contract=D['contract'])
for p in [RUN/'data/static_audit.json']:add(ref(p))
blender=['/Applications/Blender.app/Contents/MacOS/Blender','--background','--factory-startup',str(ROOT/D['protected_candidate']['path']),'--python-exit-code','1','--python',str(RUN/'scripts/validate_local_pose.py')]
argv=['/Users/leozhang/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',str(RUN/'scripts/run_supervised.py')]
def command_hash(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
task.update(inputs=list(refs.values()),commands_sha256=[command_hash(argv),command_hash(blender)],visual_acceptance=['Read-only pose method only; no visual/physical acceptance claimed'])
request={'task_id':'B42_READONLY_LOCAL_POSE','task':task,'argv':argv,'blender_argv':blender,'candidate':D['protected_candidate'],'journal_log':str((RUN/'logs/03_registered_supervised_pose.log').relative_to(ROOT)),'note':'P reviews and registers both commands; no production run by preparation; explicit unchanged guard inside supervisor; one method/one attempt/model0'}
write('registration_pose.json',request)
write('scene_manifest.json',{'source':ref(B38/'data/scene_manifest.json'),'planning_manifest':json.loads((B38/'data/dispatch.json').read_text())['module_manifest'],'candidate':D['protected_candidate'],'owned_count':25,'group_counts':{'pitch_mesh':13,'yaw_mesh':5,'fixed_mesh':4,'roots':3},'protected_count':1913,'allowed_transient_changes':['B14.laser.yaw.rotation_euler','B14.laser.pitch.rotation_euler'],'saved_changes':[]})
write('state.json',{'assignment':D['assignment'],'role':'B_WEAPONS','status':'static_prepared_pending_P_registration','candidate':D['protected_candidate'],'model_budget':0,'P02_used':2,'reserved_not_authorized':1,'readonly_attempts_used':0,'readonly_attempts_allowed':1,'method':'local XYZ Euler channels','actual_checks':'not_run','visual':'not_run','C_review':'pending','next':'P registration and exclusive execution slot; then one readonly pose run'})
print(json.dumps({'registration':ref(RUN/'data/registration_pose.json'),'bound_inputs':len(refs),'static_tests':tests,'no_production_execution':True},indent=2))
