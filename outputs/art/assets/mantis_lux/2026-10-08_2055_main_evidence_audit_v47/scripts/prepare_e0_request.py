"""Static metadata/AST preparation only; no Blender invocation or geometry calculation."""
from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38';B42=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42';B45=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2030_continuous_method_v45'
def read(p):return json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
 with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
D=read(RUN/'data/dispatch.json');refs={}
def add(q):
 assert sha(ROOT/q['path'])==q['sha256'],q['path']
 if q['path'] in refs:assert refs[q['path']]['sha256']==q['sha256']
 refs[q['path']]=q
for q in D['inputs']+[D['contract']]:add(q)
packet=read(B45/'data/fixed_handoff_v2.json')
for q in packet['files']+packet['inputs']:add(q)
# Copy original values and parent identities only. Never apply matrices to points.
licenses=read(B38/'data/internal_joint_scope.json')['licenses'];old=read(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json')['current'];neutral=read(B38/'data/reopened_snapshot_r3.json')['objects'];mapping=[]
for q in licenses:
 n=q['raw_reference']['object'];parent=old[n]['parent'];assert parent==neutral[n]['parent'];is_pitch=parent=='B14.laser.pitch';assert is_pitch or parent=='B14.laser.yaw'
 mapping.append({'original_license':q,'reference_geometry':{'path':q['raw_reference']['mesh_file'],'section':'current','object':n,'vertex_field':'vertices','coordinates':'frozen world','triangles_field':'triangles'},'source_parent':parent,'neutral_parent':neutral[n]['parent'],'reference_to_neutral':{'operation':'translate_world','xyz':q['raw_reference']['translation']},'reference_to_pose_expression':'Y*Q*D(ref_world)' if is_pitch else 'Y*D(ref_world)','mask_reference_motion':'pitch_with_yaw' if is_pitch else 'yaw_only','signed_X':{'definition':'side * X(inverse(Y) * pose_world_point)','side':q['side'],'interval_original':q['signed_x_interval'],'neutral_definition':'side * world_X'},'derived_frame':'shared yaw, with pitch for reference' if is_pitch else 'shared yaw only','original_frame_present':'frame' in q,'actual_coordinate_validation':'not_run; G0 separate registration required'})
write('G0_reference_map.json',{'status':'symbolic_map_from_existing_fields_only_pending_P_C','definition':'Y/Q frozen physical pivots; D original translation. No actual transforms evaluated.','licenses':mapping,'changed_original_mask_fields':False})
base=read(B42/'data/registration_pose.json');candidate=base['candidate'];argv=['/Users/leozhang/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',str(RUN/'scripts/run_e0_supervised.py')];blender=['/Applications/Blender.app/Contents/MacOS/Blender','--background','--factory-startup',str(ROOT/candidate['path']),'--python-exit-code','1','--python',str(RUN/'scripts/capture_e0.py')]
runtime=[{'path':p,'sha256':sha(Path(p)),'scope':'External runtime identity verified by supervisor, not a project guard evidence path'} for p in [blender[0],argv[0]]];write('runtime_bindings.json',runtime)
asts={}
for p in sorted((RUN/'scripts').glob('*.py')):
 a=ast.parse(p.read_text());asts[p.name]=len(list(ast.walk(a)));add(ref(p))
 if p.name=='capture_e0.py':
  for n in ast.walk(a):
   if isinstance(n,ast.Call):assert 'bpy.ops' not in ast.unparse(n.func)
   if isinstance(n,(ast.Assign,ast.AnnAssign,ast.AugAssign)):
    for t in n.targets if isinstance(n,ast.Assign) else [n.target]:
     if isinstance(t,ast.Attribute):assert t.attr in {'restype','argtypes'} or ast.unparse(t)=='sys.dont_write_bytecode',ast.unparse(t)
for p in sorted((RUN/'reports').glob('*.md')):add(ref(p))
for p in [RUN/'data/dispatch.json',RUN/'data/G0_reference_map.json',RUN/'data/runtime_bindings.json',ROOT/'tools/project_journal.py',ROOT/'tools/blender_workflow_guard.py']:add(ref(p))
write('static_audit.json',{'AST':asts,'G0_rows':len(mapping),'G0_missing_original_frame_rows':len([r for r in mapping if not r['original_frame_present']]),'actual_G0_geometry_runs':0,'Blender_runs':0,'source_review_minutes_used':0,'note':'Static field copy/AST/hashes only; no physics/source precision assertions'})
add(ref(RUN/'data/static_audit.json'))
task=dict(base['task']);task.update(operation='inspect',task_evidence=ref(RUN/'reports/SPEC.md'),planning_assignment_id=D['assignment'],planning_contract=D['contract'],inputs=list(refs.values()),commands_sha256=[hashlib.sha256(json.dumps(c,ensure_ascii=False,separators=(',',':')).encode()).hexdigest() for c in [argv,blender]],visual_acceptance=['Neutral-only E0 provenance capture; no geometry/visual acceptance'])
write('registration_e0.json',{'task_id':'B47_E0_PROVENANCE_CAPTURE','task':task,'argv':argv,'blender_argv':blender,'candidate':candidate,'runtime_inputs':runtime,'journal_timeout_seconds':90,'journal_log':str((RUN/'logs/02_registered_e0_capture.log').relative_to(ROOT)),'scope':'One60s/3GiB neutral-only capture;0pose_setters;no save;all runtime/project input hashes before/after;G0 not registered'})
write('scene_manifest.json',{'candidate':candidate,'owned_scope':ref(B38/'data/scene_manifest.json'),'G0_license_source':ref(B38/'data/internal_joint_scope.json'),'owned_count':25,'protected_count':1913,'restore_references':22,'pitch_mesh_count':13,'allowed_model_mutations':[],'G0_map_status':'symbolic preparation only; actual transform/topology/mask tests not run'})
write('state.json',{'assignment':D['assignment'],'role':'B_WEAPONS','status':'E0_request_prepared_pending_P_registration','model_budget':0,'model_writes':0,'render_runs':0,'E0_capture_attempts':0,'G0_actual_runs':0,'E1_runs':0,'source_review_minutes_used':0,'P02_used':2,'reserved_not_authorized':1,'next':'P inspect/register exact E0 argv and single heavy-task slot; G0 coordinate map pending separate review/registration'})
print(json.dumps({'registration':ref(RUN/'data/registration_e0.json'),'project_inputs':len(refs),'external_runtime_inputs':len(runtime),'G0_map_rows':len(mapping),'production_geometry_runs':0,'Blender_runs':0},indent=2))
