"""Metadata/source review indexing and SHA-only handoff; no geometry calculations."""
from pathlib import Path
import hashlib, json, time
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
def read(p): return json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(1048576), b''): h.update(c)
    return h.hexdigest()
def ref(p): return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
    with (RUN/'data'/n).open('x') as f: json.dump(d,f,indent=2)
request=read(RUN/'data/registration_e0.json')
capture=read(RUN/'data/e0_capture.json')
supervisor=read(RUN/'data/e0_supervisor_result.json')
assert capture['capture_completed'] and capture['protection']['full_snapshot_unchanged']
assert supervisor['exit_code']==0 and supervisor['input_hashes_before_after_equal']
assert not capture['continuous_error_proven']
sources=read(RUN/'data/source_archive_index.json')
byname={Path(x['source_path']).name:x for x in sources['files']}
definitions=[
 ('python_angle',['validate_local_pose.py:75'],[], 'B42 original radians and Euler tuple call matched', 'Bundled CPython radians implementation/constants/build not bound'),
 ('rna_storage',['rna_object.cc:3181','DNA_object_types.h:542','bpy_rna.cc:1666'],['rna_object.cc','DNA_object_types.h','bpy_rna.cc'],'Source declaration and array dispatch located','pyrna_py_to_array helper, generated RNA write code, actual binary conversion/rounding unbound; scalar branch is not tuple proof'),
 ('XYZ_matrix',['math_rotation_c.cc:1638','math_rotation_c.cc:1710'],['math_rotation_c.cc'],'Source XYZ order, double trig/intermediates and float outputs located','Actual callsite, libm error contract, complete compiled arithmetic DAG unknown'),
 ('parent_chain',['object.cc:2902','object.cc:3108','object.cc:3386','object_update.cc:54','object_update.cc:62','math_matrix_c.cc:217'],['object.cc','object_update.cc','math_matrix_c.cc'],'Source local basis and parent * parentinv * local order located','Actual compile branch/SIMD implementation, each parent type branch binding, complete roundoff chain unknown'),
 ('world_vertex',['validate_local_pose.py:25','mathutils_Matrix.cc:3031','mathutils_Matrix.cc:3076'],['mathutils_Matrix.cc'],'B42 evaluated matrix @ local vector call matched; source vector dispatch located','column_vector_multiplication and callbacks/evaluated mesh provenance not fully bound; Matrix*Matrix is not Matrix*Vector'),
 ('libm_environment',['e0_capture.json#/symbol_origins','e0_capture.json#/floating_environment'],[],'Loaded UUID and symbol origins matched; fegetround raw0 recorded','Precision contract, true callsite, matching FE ABI, FMA/FTZ unknown'),
]
nodes=[]
for id,locs,names,operation,missing in definitions:
    evidence=[ref(RUN/'data/e0_capture.json')]
    for n in names:
        q=byname[n]
        if 'path' in q:
            assert sha(ROOT/q['path'])==q['sha256']
            evidence.append({k:q[k] for k in ('path','sha256','url')})
    nodes.append({'id':id,'locators':locs,'evidence':evidence,'runtime_identity':'matched_capture_attributes_only',
                  'source_identity':'reported_revision_URL; binary_equivalence_unknown' if names else 'see_runtime_and_original_script',
                  'operation':operation,'actual_binary_operation_equivalence':'unknown','accuracy':'unknown','missing':missing})
b42=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42/scripts/validate_local_pose.py'
write('e0_node_audit.json',{'nodes':nodes,'original_setter_and_world_extraction':ref(b42),'continuous_error_proven':False,
      'source_search_stopped':True,'stop_reason':'No linked-library accuracy contract or complete actual compiled DAG; do not expand audit or sample angles',
      'no_geometry_computation':True})
# Conservative elapsed upper bound from capture start includes waits/packaging; actual source reading is less.
elapsed=time.time()-read(RUN/'data/capture_started.json')['time']
write('source_review_budget.json',{'budget_seconds':1800,'elapsed_since_capture_start_seconds':elapsed,
      'method':'Conservative upper bound on source audit including capture, coordination, archive and report preparation',
      'within_budget':elapsed<=1800,'source_review_closed_now':True})
assert elapsed<=1800
write('state_e0_complete.json',{'assignment':'P28_MAIN_EVIDENCE_AUDIT','role':'B_WEAPONS','status':'E0_capture_complete_precision_unknown_pending_C',
      'candidate':request['candidate'],'model_writes':0,'Blender_runs':1,'root_setter_calls':0,'render_runs':0,'E0_capture_attempts':1,
      'G0_actual_runs':0,'G0_preparation':'symbolic mapping only; no solver submitted','E1_runs':0,'P02_used':2,'reserved_not_authorized':1,
      'program_checks':'capture/protection/resource/hash checks passed; no new geometry proof',
      'visual_review':'not_run','C_review':'pending','user_acceptance':'not_claimed',
      'continuous_precision':'unknown','source_review_budget':ref(RUN/'data/source_review_budget.json'),
      'next':'P/C inspect fixed E0 scope and G0 mapping; any G0 real-coordinate/topology/volume run separately registered; E1 not released'})
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P28 neutral provenance capture and bounded four-entry source audit',
      'status':'E0_capture_complete_precision_unknown_pending_C','source_run':'2026-10-08_2030_continuous_method_v45',
      'main_artifacts':['reports/E0_REVIEW.md','data/e0_node_audit.json','data/state_e0_complete.json','data/fixed_handoff.json'],
      'tags':['mantis_lux','B_WEAPONS','P28','E0','G0_preparation_only','continuous_unknown','model0'],
      'note':'P serial registry only. One readonly neutral Blender capture; unchanged model. G0 symbolic map only, no geometry solver or run; E1 unknown.'})
inputs=request['task']['inputs']+[ref(ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2055_main_evidence_audit_plan_v28/data/source_archive_registration.json')]
for q in inputs+request['runtime_inputs']:
    assert sha(ROOT/q['path'])==q['sha256'],q['path']
excluded={'data/fixed_handoff.json','data/fixed_packet_check.json','logs/05_freeze_e0_packet.log','logs/06_verify_e0_packet.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and p.name!='.DS_Store' and '__pycache__' not in p.parts and p.suffix!='.pyc']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':'P28_MAIN_EVIDENCE_AUDIT','candidate':request['candidate'],
      'contract':request['task']['planning_contract'],'status':'E0_complete_precision_unknown_G0_symbolic_only',
      'files':files,'inputs':inputs,'runtime_inputs':request['runtime_inputs'],'excluded_self_reference_metadata':sorted(excluded),
      'budget_used':{'model':0,'Blender':1,'geometry':0,'render':0},'current_report':'reports/E0_REVIEW.md',
      'current_state':'data/state_e0_complete.json','limits':'No continuous error bound, geometry/volume/visual or model acceptance; C pending'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(inputs),'runtime_inputs':2,'source_budget_seconds':elapsed},indent=2))
