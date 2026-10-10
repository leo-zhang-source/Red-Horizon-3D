from pathlib import Path
import json,hashlib,sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
op,label,blend,script=sys.argv[1:5];extra=sys.argv[5:]
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',blend,'--python',script]+extra
ctl=ROOT/'config/blender_workflow_control.json';d=json.loads(ctl.read_text());tid='B14_'+label
ref=lambda p:{'path':str(Path(p).relative_to(ROOT)) if Path(p).is_absolute() else str(p),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()}
inputs=[ref(blend)]+[ref(p) for p in sorted((RUN/'scripts').glob('*.py'))]+[ref(RUN/'data/removal_targets.json')]
d['tasks'][tid]={'operation':op,'role':'B','thread_id':'01a11a29-9f49-7192-bd0a-cb0fe370a73c','scope_revision':d['scope_revision'],'authorization_id':d['authorization']['id'],'writes_model':op=='blockout','write_scope':'mother_scene' if op=='blockout' else None,'task_evidence':ref(RUN/'reports/SPEC.md'),'inputs':inputs,'commands_sha256':[command_hash(cmd)],'design_contract':d['approved_design_briefs'][0],'design_references':d['approved_design_references'],'visual_acceptance':['Wide recessed exhaust and continuous shoulder','Faceted optical weapons with visible U support','Swept broad-root fins and three distinct armor regions','Segmented core compression ring and broad multi-level braces']}
ctl.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');(RUN/'data'/('command_'+label+'.json')).write_text(json.dumps({'task':tid,'argv':cmd},indent=2));print(tid)
