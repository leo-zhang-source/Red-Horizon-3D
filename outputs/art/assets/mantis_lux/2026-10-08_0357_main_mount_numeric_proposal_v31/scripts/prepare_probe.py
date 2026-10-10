from pathlib import Path
import json,hashlib,sys,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
d=json.loads((RUN/'data/dispatch.json').read_text());refs=d['inputs']
for r in refs+[d['contract']]:assert ref(ROOT/r['path'])['sha256']==r['sha256']
write=lambda p,t:(RUN/p).write_text(t,encoding='utf-8')
write('reports/PROBE_SCOPE.md','# P12 full contextual geometry extraction\nRead frozen B24 correction1 and v06 only. Extract all evaluated mesh vertices/triangles and all object world matrices, parent/material names. Includes all current non-target objects plus all22 v06 restored objects; no region crop. Source files remain unchanged, no save/create/transform or rendering. Output data/full_actual_geometry.json; no proposed geometry.\n')
cmd=['/Applications/Blender.app/Contents/MacOS/Blender','-b',refs[3]['path'],'--python-exit-code','1','--python',str((RUN/'scripts/probe_full_geometry.py').relative_to(ROOT))]
old=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/registration_probe_self_pairs.json').read_text())['task']
old.update(task_evidence=ref(RUN/'reports/PROBE_SCOPE.md'),planning_assignment_id=d['assignment'],planning_contract=d['contract'],design_references=[refs[0],refs[-1]],inputs=refs+[ref(RUN/'scripts/probe_full_geometry.py'),ref(RUN/'data/dispatch.json')],commands_sha256=[command_hash(cmd)])
write('data/registration_probe.json',json.dumps({'task_id':'B31_FULL_CONTEXT_PROBE','task':old,'argv':cmd},indent=2)+'\n')
write('data/inputs.json',json.dumps(refs+[d['contract']],indent=2)+'\n')
for p in (RUN/'scripts').glob('*.py'):ast.parse(p.read_text())
print('read-only probe registration ready; input hashes verified; no Blender execution')
