from pathlib import Path
import json,hashlib,sys,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
d=json.loads((ROOT/'config/blender_workflow_control.json').read_text());ins=json.loads((RUN/'data/inputs.json').read_text());s=RUN/'scripts/inspect_weapons.py';ast.parse(s.read_text())
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',ins['candidate']['path'],'--python',str(s.relative_to(ROOT))]
task={'operation':'inspect','role':'B','thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','scope_revision':d['scope_revision'],'authorization_id':d['authorization']['id'],'writes_model':False,'task_evidence':ref(RUN/'reports/SPEC.md'),'planning_assignment_id':'P01_B_WEAPONS_DIAG','planning_contract':ins['planning_contract'],'inputs':[ins['baseline'],ins['candidate'],ref(s),ref(RUN/'data/inputs.json')],'commands_sha256':[command_hash(cmd)]}
for ref0 in task['inputs']+ins['release_files']+[ins['planning_contract']]:assert hashlib.sha256((ROOT/ref0['path']).read_bytes()).hexdigest()==ref0['sha256'],ref0['path']
(RUN/'data/command_registration.json').write_text(json.dumps({'task_id':'B15_WEAPONS_INSPECT_R3','task':task,'argv':cmd,'read_only_note':'No config writes, objects created, transformations assigned, renders, or blend save. Only read-only opening baseline and evaluated mesh snapshots; copied vertex matrices test sampled poses.'},indent=2));print('Ready for P review; no Blender executed. Script SHA',ref(s)['sha256'])
