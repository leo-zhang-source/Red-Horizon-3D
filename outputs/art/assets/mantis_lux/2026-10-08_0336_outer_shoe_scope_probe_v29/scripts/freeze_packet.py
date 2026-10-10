import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x in json.loads((R/'data/inputs.json').read_text()):assert sha(ROOT/x['path'])==x['sha256']
reg=json.loads((R/'data/registration_inspect.json').read_text())
for x in reg['task']['inputs']:assert sha(ROOT/x['path'])==x['sha256']
s=json.loads((R/'data/summary.json').read_text());assert s['all_passed'] and s['model_changes']==0
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and p.name not in ['fixed_handoff.json','08_freeze_packet.log'] and '__pycache__' not in p.parts and p.suffix!='.pyc']
packet={'assignment':'P10_OUTER_SHOE_SCOPE_PROBE','files':files,'model_changes':0,'model_attempts':0,'repair_authorized':False,'report':str((R/'reports/DELIVERY.md').relative_to(ROOT)),'scope':'readonly complete outer.1 topology, upper brace contact full-area map and world-Z thickness; no model appearance or future scope approval','next':'P routes evidence to C/A before any new model contract','excluded':['data/fixed_handoff.json','logs/08_freeze_packet.log']};p=R/'data/fixed_handoff.json';p.write_text(json.dumps(packet,indent=2))
for x in files:assert sha(ROOT/x['path'])==x['sha256']
print(json.dumps({'files':len(files),'fixed_handoff_sha256':sha(p),'report_sha256':sha(R/'reports/DELIVERY.md'),'registered_script_sha256':sha(R/'scripts/inspect_shoe.py'),'source_inputs_and_packet_verified':True}))
