import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ref in json.loads((R/'data/inputs.json').read_text()):assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
cp=R/'models/checkpoints/carrier05_context_technical_checkpoint.blend';assert sha(cp)=='ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4'
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and p.name!='fixed_handoff.json' and p.name!='11_freeze_packet.log' and '__pycache__' not in p.parts and p.suffix!='.pyc']
packet={'assignment':'P09_CORE_CHECKPOINT_BASE_PROBE','files':files,'model_repair_authorized':False,'new_model_count':0,'checkpoint_scope':'carrier05 only; contextual file other1942 objects remain unaccepted','diagnosis_report':str((R/'reports/DIAGNOSIS.md').relative_to(ROOT)),'next':'C diagnostic boundary review, A scope decision, complete registered shoe topology extraction; P freezes subsequent contract only afterward','excluded_self_and_live_log':['data/fixed_handoff.json','logs/11_freeze_packet.log']}
p=R/'data/fixed_handoff.json';p.write_text(json.dumps(packet,indent=2))
for x in files:assert sha(ROOT/x['path'])==x['sha256']
print(json.dumps({'files':len(files),'fixed_packet_sha256':sha(p),'report_sha256':sha(R/'reports/DIAGNOSIS.md'),'checkpoint_sha256':sha(cp),'all_inputs_and_frozen_files_verified':True}))
