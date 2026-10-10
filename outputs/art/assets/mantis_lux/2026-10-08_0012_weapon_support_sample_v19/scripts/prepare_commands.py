from pathlib import Path
import json,hashlib,sys,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
I=json.loads((RUN/'data/inputs.json').read_text());D=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
for r in [I['baseline'],I['candidate'],I['planning_contract'],I['design_brief'],I['C_review']]+I['design_references']:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
operation,label,blend,script=sys.argv[1:5];cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',blend,'--python-exit-code','1','--python',str((RUN/'scripts'/script).relative_to(ROOT))]
if operation=='module':cmd +=['--',label]
task={'operation':operation,'role':'B','thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','scope_revision':D['scope_revision'],'authorization_id':D['authorization']['id'],'writes_model':operation=='module','write_scope':'isolated_module' if operation=='module' else None,'task_evidence':ref(RUN/'reports/SPEC.md'),'planning_assignment_id':I['assignment_id'],'planning_contract':I['planning_contract'],'design_contract':I['design_brief'],'design_references':I['design_references'],'visual_acceptance':['Low stable shell-conforming main support with continuous structural webs','Preserve faceted optical body and visible yaw/pitch support','No high opaque wedge or illegal body/yoke intersection'],'inputs':[I['baseline'],I['candidate'],ref(RUN/'scripts'/script),ref(RUN/'scripts/scene_records.py'),ref(RUN/'data/inputs.json')],'commands_sha256':[command_hash(cmd)]}
if blend!=I['candidate']['path']:task['inputs'].append(ref(ROOT/blend))
(RUN/'data'/('registration_'+operation+'_'+label+'.json')).write_text(json.dumps({'task_id':'B19_'+operation.upper()+'_'+label.upper(),'task':task,'argv':cmd},indent=2));print('Prepared',operation,label,'No config changed or Blender executed.')
