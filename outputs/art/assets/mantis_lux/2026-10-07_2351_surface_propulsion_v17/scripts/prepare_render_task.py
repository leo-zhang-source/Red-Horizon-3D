from pathlib import Path
import sys,json,hashlib,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
r=json.loads((RUN/'data/inspect_task.json').read_text());s=RUN/'scripts/render_surface_readonly.py';ast.parse(s.read_text());ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
r['suggested_task_id']='P01_B_SURFACE_RENDER_R3';r['task']['operation']='render';r['argv'][-1]=str(s.relative_to(ROOT));r['task']['inputs'][0]=ref(s);r['task']['commands_sha256']=[command_hash(r['argv'])];r['log']=str((RUN/'logs/04_render_r3.log').relative_to(ROOT));r['review_note']='Fixed R3 8 diagnostic views; transient cameras/render settings only, original geometry/materials/lights/world preserved; no blend save; source hash before/after.'
(RUN/'data/render_task.json').write_text(json.dumps(r,indent=2));print(ref(RUN/'data/render_task.json'))
