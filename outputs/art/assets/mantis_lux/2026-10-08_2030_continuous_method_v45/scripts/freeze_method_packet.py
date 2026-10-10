"""P26 metadata only: existing-field copies and SHA checks, never geometry evaluation."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38';B42=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42';B43=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43'
def read(p):return json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(name,d):
 with (RUN/'data'/name).open('x') as f:json.dump(d,f,indent=2,ensure_ascii=False)
D=read(RUN/'data/dispatch.json');inputs={}
def add(q):
 p=ROOT/q['path'];assert sha(p)==q['sha256'],q['path']
 if q['path'] in inputs:assert inputs[q['path']]['sha256']==q['sha256']
 inputs[q['path']]=q
for q in [D['contract']]+D['inputs']:add(q)
for p in [B43/'data/fixed_handoff.json',B42/'data/fixed_handoff.json']:
 packet=read(p)
 for q in packet['files']+packet['inputs']:add(q)
for p in [RUN/'data/dispatch.json',ROOT/'tools/project_journal.py']:add(ref(p))
source=read(B43/'data/exact_source_coverage.json');interfaces=read(B43/'data/interfaces.json');samples=read(B43/'data/external_samples.json');prior=read(B38/'data/motion_internal_actual_schema2.json');joints=read(B38/'data/internal_joint_scope.json')
selected=[]
for pair in [['B14.laser.fitted_plinth','B21.laser.support.yaw_bridge'],['B14.laser.foundation','B21.laser.support.yaw_bridge'],['B21.laser.support.yaw_bridge','B14.laser.optical_hull'],['B21.laser.support.yaw_bridge','B14.laser.rear_collar']]:
 rows=[r for r in prior['all231_pair_bounds'] if r['pair']==pair];assert len(rows)==1
 selected.append({'original_record':rows[0],'scope':'Prior failed B38 diagnostic mathematical scalar bound only; not a newly proven actual continuous clearance. Original passed field retained as historical data, not B45 acceptance.'})
write('evidence_index.json',{'scope':'Existing fields copied only; no new min-distance or geometric calculation','fixed_source':{'source':ref(B43/'data/exact_source_coverage.json'),'source_triangle_count':source['source_triangle_count'],'zero_projected_source_count':source['zero_projected_source_count'],'results':[{'object':r['object'],'minimum_all_source_gap_exact':r['minimum_all_source_gap_exact'],'thickness':r['thickness'],'fixed_stack':r['fixed_stack'],'passed_in_B43':r['passed']} for r in source['results']],'acceptance':'B43 author result; C2029 review pending at proposal preparation'},'sampled_actual_interfaces':{'source':ref(B43/'data/interfaces.json'),'yaw_positions_checked':interfaces['yaw_positions_checked'],'failures':interfaces['failures'],'scope':'Area subchecks, not full complementary slot/finite contact/volume'},'sampled_external_surfaces':{'source':ref(B43/'data/external_samples.json'),'status':samples['status'],'external_meshes':samples['external_meshes'],'external_triangles':samples['external_triangles'],'exact_triangle_pairs_tested':samples['exact_triangle_pairs_tested'],'conflicts':samples['conflicts'],'unknown':samples['unknown'],'minimum_distance_lower_bound':None,'reason':'No stored full-distance certificate; no inference from sampled nonintersection'},'old_internal_diagnostics':{'source':ref(B38/'data/motion_internal_actual_schema2.json'),'records':selected,'old_motion_gate_max_coordinate_error':prior['vertex_matrix_comparisons_max_error_m'],'acceptance':'Old motion gate failed; never imported as current pose evidence'},'sampled_evaluation':{'source':ref(B42/'data/pose_result.json'),'summary':read(B42/'data/pose_result.json')['summary'],'scope':'117 samples only; not global evaluator bounds'}})
write('frozen_joint_licenses.json',{'source':ref(B38/'data/internal_joint_scope.json'),'licenses':joints['licenses'],'copy_scope':'Exact old field copy; no changed masks/parameters. Future proof must independently reference frozen source geometry, not construct masks from detected intersections.'})
oldD=read(B38/'data/dispatch.json');manifest=read(ROOT/oldD['module_manifest']['path']);snapshot=read(B38/'data/reopened_snapshot_r3.json');ids=manifest['roots']+manifest['support_geometry_ids']+manifest['body_rigid_only_ids'];candidate=read(B42/'data/registration_pose.json')['candidate']
write('scene_manifest.json',{'scope':'Read-only method ownership metadata, no scene changes','candidate':candidate,'P19_module_manifest':oldD['module_manifest'],'snapshot':ref(B38/'data/reopened_snapshot_r3.json'),'owned_objects':{n:{'type':snapshot['objects'][n]['type'],'parent':snapshot['objects'][n]['parent']} for n in ids},'protected_non_target_ids':manifest['protected_non_target_ids'],'allowed_model_mutations':[],'assembly_writer':'No assembly task assigned; no mother-scene writer in this batch','interfaces':'Frozen10 joint masks copied separately; P19/P24 area/source/overhang constraints unchanged'})
write('state.json',{'assignment':D['assignment'],'role':'B_WEAPONS','status':'fixed_method_proposal_actual_continuous_bound_unknown_P_C_review_pending','method_stage':'M2 method/specification preparation only','candidate':candidate,'last_accepted_model_in_this_batch':None,'model_attempts':0,'production_numeric_runs':0,'Blender_runs':0,'render_runs':0,'P02_used':2,'reserved_not_authorized':1,'B43_first3':'author pass, C2029 reviewing; no conclusion inherited beyond scope','actual_global_evaluator_bound':'unknown: build/libm/operation-path precision provenance not yet bound','continuous_clearance':'not_proven','internal_finite_contact_and_containment':'method proposed; no new geometry execution','visual_review':'not_run','C_method_review':'pending','user_acceptance':'not_claimed','next':'P scope/hash review then C method assessment; any E0/G0/E1 implementation/run needs new dispatch and frozen registration'})
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P26 actual continuous Euler and finite-contact proof method proposal','status':'fixed_method_proposal_actual_continuous_bound_unknown_P_C_review_pending','source_run':'2026-10-08_2011_main_physical_checks_v43','main_artifacts':['reports/HANDOFF.md','reports/METHOD_PROPOSAL.md','reports/ASSUMPTIONS_AND_EVIDENCE.md','data/evidence_index.json','data/fixed_handoff.json'],'tags':['mantis_lux','B_WEAPONS','P26','method_only','continuous_unknown','model0'],'note':'P serial registration only. No production geometry/numeric/Blender/render; future finite evidence audit or neutral-volume check is a proposal, not authorization.'})
write('input_references.json',list(inputs.values()))
excluded={'data/fixed_handoff.json','data/fixed_handoff_verification.json','logs/01_freeze_method_packet.log','logs/02_verify_method_packet.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and '__pycache__' not in p.parts and p.suffix!='.pyc' and p.name!='.DS_Store']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':D['assignment'],'status':'method_proposal_only_actual_continuous_bound_unknown','candidate':candidate,'contract':D['contract'],'inputs':list(inputs.values()),'files':files,'excluded_self_reference_metadata':sorted(excluded),'budget_used':{'model':0,'production_numeric':0,'Blender':0,'render':0},'limitations':'No new geometric computation/proof; only existing-field copy and hashes. Methods/resource limits proposed for separate P/C review.'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(inputs),'all_production_budgets_used':0},indent=2))
