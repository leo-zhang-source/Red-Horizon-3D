from pathlib import Path
import sys,json,hashlib,ast
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));from blender_workflow_guard import command_hash
q=json.loads((RUN/'data/registration_extract_r3.json').read_text());result=json.loads((RUN/'data/reopen_check_r3.json').read_text());assert not result['failed'];q['task_id']='B38_ACTUAL_NUMERIC_CHECKS';q['argv']=[str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'),str((RUN/'scripts/run_actual_checks.py').relative_to(ROOT))];q['task']['commands_sha256']=[command_hash(q['argv'])]
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
files=['reports/ACTUAL_CHECK_PLAN.md','data/actual_geometry_r3.json','data/actual_pose_matrices_r3.json','data/reopened_snapshot_r3.json','data/support_topology_r3.json','data/reopen_check_r3.json','logs/15_registered_reopen_r3.log']
scripts=['run_actual_checks.py','actual_adapter.py','actual_deck_math.py','check_self_intersections.py','check_motion_actual.py','check_interfaces.py','check_external_samples.py','continuous_envelope.py','containment_check.py','source_exclusion.py','frame_source_actual.py','check_entry_clearance.py']
files+=['scripts/'+n for n in scripts];q['task']['inputs'] +=[ref(RUN/p) for p in files]+[ref(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/scripts/decimal_predicates.py')];q['task']['task_evidence']=ref(RUN/'reports/ACTUAL_CHECK_PLAN.md');q['candidate_sha256']=json.loads((RUN/'data/build_result.json').read_text())['sha256'];q['note']='One read-only numeric sequence on_r3 actual geometry/matrices; stop first failed stage, no model writes, no render. Old failed outputs remain immutable.'
for n in scripts:ast.parse((RUN/'scripts'/n).read_text())
for x in q['task']['inputs']:assert hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
# Explicit audit of all geometry adapters, no accidental first/R2 extraction reads.
for n in ['actual_adapter.py','actual_deck_math.py','check_self_intersections.py']:
 s=(RUN/'scripts'/n).read_text();assert 'data/actual_geometry_r3.json' in s and 'data/actual_geometry.json' not in s and 'data/actual_geometry_r2.json' not in s
assert 'data/actual_pose_matrices_r3.json' in (RUN/'scripts/check_motion_actual.py').read_text()
assert not (RUN/'data/registration_actual_checks.json').exists();(RUN/'data/registration_actual_checks.json').write_text(json.dumps(q,indent=2));hashes={}
for p in ['workfiles/main_mount_correction2.blend','scripts/extract_check.py','scripts/extract_check_r2.py','logs/08_registered_reopen_extract.log','logs/12_registered_reopen_r2.log','data/actual_geometry_r3.json','data/actual_pose_matrices_r3.json','data/reopen_check_r3.json']:hashes[p]=ref(RUN/p)['sha256']
(RUN/'data/R3_results_and_preservation.json').write_text(json.dumps({'R3_checks':len(result['checks']),'failed':result['failed'],'hashes':hashes,'old_failed_input_hashes_still_valid':True,'R3_seconds':result['seconds'],'R3_rss_bytes':result['rss_bytes'],'next_request':ref(RUN/'data/registration_actual_checks.json')},indent=2));print('R3_CHECKS',len(result['checks']),'FAILED',len(result['failed']));print('REQUEST',ref(RUN/'data/registration_actual_checks.json'));print('BOUND_INPUTS',len(q['task']['inputs']))
