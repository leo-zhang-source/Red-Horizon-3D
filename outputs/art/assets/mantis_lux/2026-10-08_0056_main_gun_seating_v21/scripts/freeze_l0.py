from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((RUN/'data/build_l0.json').read_text());assert sha(ROOT/b['candidate'])==b['sha256']
for name in ['check_l0.json','yaw_sweep_l0.json']:
 d=json.loads((RUN/'data'/name).read_text());assert d['sha256']==b['sha256'] and d['passed']
metrics=json.loads((RUN/'renders/preview/l0/metrics.json').read_text());assert metrics['candidate_sha256']==b['sha256'] and len(metrics['seconds'])==6
for name in metrics['seconds']:assert (RUN/'renders/preview/l0'/(name+'.png')).is_file()
i=json.loads((RUN/'data/inputs.json').read_text())
for r in [i['baseline'],i['candidate'],i['planning_contract'],i['A_decision'],i['design_brief']]+i['design_references']:assert sha(ROOT/r['path'])==r['sha256']
files={str(p.relative_to(RUN)):sha(p) for directory in ['workfiles','reports','scripts','data','renders/preview/l0'] for p in (RUN/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc','.blend1'] and p.name not in ['fixed_handoff.json','source_snapshot.json']}
out={'candidate':{'path':b['candidate'],'sha256':b['sha256']},'planning_contract':i['planning_contract'],'technical_status':'18+3 scoped checks passed','visual_status':'B not passed: pedestal stance persists; C pending','files':files,'delivery_exclusions':['reference objects are not module payload','__pycache__ / pyc / backups not delivery','no final checkpoint or current update']}
(RUN/'data/fixed_handoff.json').write_text(json.dumps(out,indent=2));print('Fixed',len(files),'files; model and inputs unchanged; technical scoped pass, visual not passed.')
