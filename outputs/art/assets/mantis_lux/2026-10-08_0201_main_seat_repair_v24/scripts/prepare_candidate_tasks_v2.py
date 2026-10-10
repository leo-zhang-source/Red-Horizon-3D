from pathlib import Path
import json,hashlib,sys,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()};I=json.loads((RUN/'data/inputs.json').read_text());C=json.loads((ROOT/'config/blender_workflow_control.json').read_text());release=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_0201_main_seat_repair_plan_v05/data/v2_spec_release.json';R=json.loads(release.read_text())
for item in list(I.values())+list(R.values()):
 if isinstance(item,dict) and 'path' in item:assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256']
operation,label,blend,script=sys.argv[1:5]
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',blend,'--python-exit-code','1','--python',str((RUN/'scripts'/script).relative_to(ROOT))]
inputs=[I['candidate'],I['v06'],ref(release),R['A_effect_trial_decision'],R['B_technical_spec'],R['B_parameters'],R['A_viewed_diagram']]+[ref(RUN/p) for p in ['scripts/'+script,'scripts/scene_records.py','data/inputs.json','data/target_groups.json','data/actual_geometry.json','data/vertical_axis_candidate_v2.json','data/seat_sections_v2.json']]
if (RUN/'scripts/check_geometry_math.py').exists():inputs.append(ref(RUN/'scripts/check_geometry_math.py'))
if (RUN/'scripts/check_geometry_math_v2.py').exists():inputs.append(ref(RUN/'scripts/check_geometry_math_v2.py'))
if blend!=I['candidate']['path']:inputs.append(ref(ROOT/blend))
task={'operation':operation,'role':'B','thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','scope_revision':C['scope_revision'],'authorization_id':C['authorization']['id'],'writes_model':operation=='module','write_scope':'isolated_module' if operation=='module' else None,'task_evidence':R['B_technical_spec'],'planning_assignment_id':'P05_MAIN_SEAT_REPAIR','planning_contract':I['planning_contract'],'design_contract':I['A_brief'],'design_references':[I['v09_concept'],I['A_feedback'],R['A_effect_trial_decision']],'visual_acceptance':['Broad low real seat transitions to sloped original deck; no isolated black pedestal or high wedge','Preserve complete protected heavy optical body and world-Z yaw/independent pitch','Original same-camera front/side/rear/context/extreme plus low-aft evidence; visual not inferred from hard tests'],'inputs':inputs,'commands_sha256':[command_hash(cmd)]}
(RUN/'data'/('registration_'+label+'.json')).write_text(json.dumps({'task_id':'B24_'+label.upper(),'task':task,'argv':cmd},indent=2));print('Prepared',label,'syntax and source/freeze verified, no Blender execution')
