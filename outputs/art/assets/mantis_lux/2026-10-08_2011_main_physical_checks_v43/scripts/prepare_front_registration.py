"""Static toy controls/AST/hash preparation only. Never imports actual_adapter."""
from pathlib import Path
import sys,json,hashlib,ast,runpy
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];B42=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42';B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38'
sys.path.insert(0,str(RUN/'scripts'))
for n in ['test_exact_source_primitives.py','test_exact_geometry.py']:runpy.run_path(str(RUN/'scripts'/n),run_name='__main__')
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
 p=ROOT/q['path'];assert sha(p)==q['sha256'],q['path']
 if q['path'] in refs:assert refs[q['path']]['sha256']==q['sha256']
 refs[q['path']]=q
for q in D['inputs']+[D['contract']]:add(q)
packet=json.loads((B42/'data/fixed_handoff.json').read_text())
for q in packet['files']+packet['inputs']:add(q)
manifest_path=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2011_main_physical_checks_plan_v24/data/module_manifest.json';add(ref(manifest_path))
parsed={}
for p in sorted((RUN/'scripts').glob('*.py')):
 a=ast.parse(p.read_text());parsed[p.name]=len(list(ast.walk(a)));add(ref(p))
 if p.name not in ['prepare_front_registration.py']:
  for n in ast.walk(a):
   if isinstance(n,ast.Import):assert all(alias.name!='bpy' for alias in n.names)
   if isinstance(n,ast.ImportFrom):assert n.module!='bpy'
   if isinstance(n,ast.Call):assert 'save_as_mainfile' not in ast.unparse(n.func)
for p in sorted((RUN/'reports').glob('*.md')):add(ref(p))
for p in [RUN/'data/dispatch.json',RUN/'data/exact_source_primitive_controls.json',RUN/'data/exact_geometry_controls.json',ROOT/'tools/project_journal.py',ROOT/'tools/blender_workflow_guard.py']:add(ref(p))
write('static_preparation.json',{'AST_parsed':parsed,'production_runs':0,'Blender_runs':0,'source_fixture_count':14,'geometry_fixture_count':11,'dependency_hash_checks':len(refs),'scope':'Static code and synthetic toy algorithms only; never evaluated candidate/pose geometry'})
add(ref(RUN/'data/static_preparation.json'))
base=json.loads((B42/'data/registration_pose.json').read_text())['task'];task=dict(base);task.update(task_evidence=ref(RUN/'reports/SPEC.md'),planning_assignment_id=D['assignment'],planning_contract=D['contract'],inputs=list(refs.values()),visual_acceptance=['No visual acceptance claimed; first three physical subchecks only'])
argv=['/Users/leozhang/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',str(RUN/'scripts/run_stage_sequence.py')];task['commands_sha256']=[hashlib.sha256(json.dumps(argv,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()]
write('registration_front_checks.json',{'task_id':'B43_FRONT_PHYSICAL_CHECKS','task':task,'argv':argv,'candidate':D['inputs'][0],'journal_timeout_seconds':1230,'journal_log':str((RUN/'logs/02_registered_front_checks.log').relative_to(ROOT)),'stages':['1 exact source/foot/thickness/stack','2 actual interface area subset; full complementary/contact/volume pending','3 actual117 sampled external surface'],'not_authorized_here':['continuous real-Euler certificate','internal finite-region/volume/complement','frame full-continuous source','open-hull full-motion occupied exclusion','entry/path full-motion clearance','render'],'model_writes':False})
write('scene_manifest.json',{'P24_manifest':ref(manifest_path),'B38_actual_manifest':ref(B38/'data/scene_manifest.json'),'B42_actual_pose_index':ref(B42/'data/pose_index.json'),'owned_objects':25,'protected_objects':1913,'restored_reference_objects':22,'external_meshes':1857,'external_triangles':96573,'writes':'No model or scene properties; data/report output only','actual_motion_input':'B42 world_vertices, not old B38 world-matrix poses or ideal transformed vertices'})
write('state.json',{'assignment':D['assignment'],'role':'B_WEAPONS','status':'front_checks_static_prepared_pending_P_registration','model_budget':0,'P02_used':2,'reserved_not_authorized':1,'production_runs':0,'stage1':'not_run','stage2':'area_subcheck_not_run; full finite_contact/complement_pending','stage3':'not_run','stage4':'unknown_pending_valid_actual_Euler_full_domain_bound','stages5to8':'not_run','render':'not_authorized','C_review':'not_run','next':'P review/register first3 staged subchecks; no production pre-run'})
print(json.dumps({'registration':ref(RUN/'data/registration_front_checks.json'),'bound_inputs':len(refs),'source_fixtures':14,'geometry_fixtures':11,'candidate_runs':0,'continuous_status':'unknown; not registered'},indent=2))
