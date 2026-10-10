from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());R=Path(__file__).resolve().parents[1];rel=R.relative_to(ROOT)
def ref(p):return {'path':str(p),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()}
A=json.loads((R/'data/assembly_result.json').read_text());assert ref(A['output']['path'])==A['output']
d=json.loads((R/'data/request_assembly_r1.json').read_text());req=rel/'data/request_check.json';d.update(task_id='P38_B58_CONTEXT_CHECK',outer_argv=d['outer_argv'][:-1]+[str(req)],worker_argv=['/Applications/Blender.app/Contents/MacOS/Blender','-b','--python-exit-code','1','--python',str(rel/'scripts/check_context.py')],inner_log=str(rel/'logs/06_check_blender.log'),started_marker=str(rel/'data/check_started.json'),result_path=str(rel/'data/check_supervisor_result.json'))
d['inputs']=[ref(p) for p in [A['output']['path'],A['inputs']['source']['path'],A['inputs']['candidate']['path'],rel/'data/assembly_result.json',rel/'scripts/check_context.py',rel/'scripts/read_utils.py',d['outer_argv'][1],'outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/scripts/supervisor_support.py']]
(ROOT/req).write_text(json.dumps(d,indent=2));print(json.dumps({'request':ref(req),'output':A['output']},indent=2))
s=json.loads((R/'data/state.json').read_text());s.update(status='assembled_pending_reopen',blender_executed=True,context_candidate=A['output'],next_action='P registered independent context check');(R/'data/state.json').write_text(json.dumps(s,indent=2))
