from pathlib import Path
import json,hashlib,sys,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
I=json.loads((RUN/'data/inputs.json').read_text());D=json.loads((ROOT/'config/blender_workflow_control.json').read_text());ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
for r in I.values():
 if isinstance(r,dict) and 'path' in r:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',I['candidate']['path'],'--python-exit-code','1','--python',str((RUN/'scripts/probe_seat.py').relative_to(ROOT))]
task={'operation':'check','role':'B','thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','scope_revision':D['scope_revision'],'authorization_id':D['authorization']['id'],'writes_model':False,'write_scope':None,'task_evidence':ref(RUN/'reports/PROBE_SCOPE.md'),'planning_assignment_id':'P05_MAIN_SEAT_REPAIR','planning_contract':I['planning_contract'],'design_contract':I['A_brief'],'design_references':[I['v09_concept'],I['A_feedback'],I['A_boundary']],'visual_acceptance':['Read-only source/footprint data for broad low seat; no visual model approval'],'inputs':[I['candidate'],I['v06'],ref(RUN/'scripts/probe_seat.py'),ref(RUN/'data/inputs.json'),ref(RUN/'data/target_groups.json')],'commands_sha256':[command_hash(cmd)]}
(RUN/'data/registration_probe.json').write_text(json.dumps({'task_id':'B24_PROBE_SEAT','task':task,'argv':cmd},indent=2));print('Probe syntax and inputs verified; registration ready; no Blender run')
