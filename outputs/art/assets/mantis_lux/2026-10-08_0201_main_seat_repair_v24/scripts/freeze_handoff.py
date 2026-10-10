from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=RUN/'data/fixed_handoff.json'
assert not out.exists(), 'Preserve existing frozen packet'
files=[]
for folder in ['reports','data','scripts','workfiles','renders','logs']:
 for p in sorted((RUN/folder).rglob('*')):
  if not p.is_file() or '__pycache__' in p.parts or p.suffix in ['.pyc','.blend1'] or p.name=='.DS_Store':continue
  if folder=='logs' and int(p.name.split('_')[0])>=30:continue
  files.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size})
d={'schema_version':1,'role':'B_WEAPONS','assignment':'P05_MAIN_SEAT_REPAIR','candidate_sha256':'fded2c7295acfe6b67723269365182b27255028e0e3f0d3a0785e71d24c3d2f6','status':'diagnostic_handoff_visual_and_coplanar_failed_not_checkpoint','files':files,'excluded':['cache/temporary/backup files','logs30+ created during or after freeze to avoid hashing live/self-referential logs'],'primary_report':str((RUN/'reports/CORRECTION1_HANDOFF.md').relative_to(ROOT)),'original_failures_preserved':True,'C_independent_review':'pending','A_design_acceptance':'pending','next_model_authorized':False,'processes_running':False,'heavy_slot_released':True}
out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('frozen_files',len(files),'packet_sha256',sha(out))
