from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
refs=json.loads((P/'data/inputs.json').read_text())
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1741_core_checkpoint_sector06_probe_v36';d=json.loads((B/'data/fixed_handoff.json').read_text())
for path,h in d['files_sha256'].items():assert sha(B/path)==h,path
(P/'data/input_check.json').write_text(json.dumps({'fixed_inputs':len(refs),'B36_files':len(d['files_sha256']),'status':'pass','geometry_computed':False},indent=2)+'\n');print('fixed inputs and B36 package unchanged')
