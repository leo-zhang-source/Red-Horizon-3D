from pathlib import Path
import sys,json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
ctl=json.loads((ROOT/'config/blender_workflow_control.json').read_text());a=ctl['planning_assignments']['P01_B_SURFACE_DIAG'];p=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01';inp=json.loads((p/'data/inputs.json').read_text())
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
script=RUN/'scripts/inspect_surface.py';ast.parse(script.read_text());r3=next(x for x in inp['candidate_inventory'] if 'r3.blend' in x['path'])
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',r3['path'],'--python-exit-code','1','--python',str(script.relative_to(ROOT))]
inputs=[ref(script),ref(RUN/'data/ownership.json'),ref(p/'data/inputs.json'),ref(p/'data/plan_release.json'),inp['baseline'],r3]
task={'operation':'inspect','role':'B','thread_id':a['B_thread_id'],'scope_revision':ctl['scope_revision'],'authorization_id':ctl['authorization']['id'],'writes_model':False,'write_scope':'isolated_module','task_evidence':ref(RUN/'reports/SPEC.md'),'inputs':inputs,'commands_sha256':[command_hash(cmd)],'planning_assignment_id':'P01_B_SURFACE_DIAG','planning_contract':a['planning_contract'],'design_contract':a['design_contract']}
(RUN/'data/inspect_task.json').write_text(json.dumps({'suggested_task_id':'P01_B_SURFACE_INSPECT_R3','task':task,'argv':cmd,'log':str((RUN/'logs/02_inspect_r3.log').relative_to(ROOT)),'review_note':'Read-only bpy evaluation and two open_mainfile reads; no create/remove/save/transform/render APIs; JSON only in v17.'},indent=2));print(json.dumps({'task_json':str(RUN/'data/inspect_task.json'),'sha256':hashlib.sha256((RUN/'data/inspect_task.json').read_bytes()).hexdigest(),'script_sha256':ref(script)['sha256']}))
