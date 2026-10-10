from pathlib import Path
import json,hashlib,re
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parents[1];checks=[]
def ck(n,ok,d=None):checks.append({'name':n,'passed':bool(ok),'detail':d})
for n in ['check_reopen.json','check_additional_planar.json','module_reopen_r1.json','visual_review.json','export_check.json']:ck(n,json.loads((R/'data'/n).read_text())['passed'])
p=R/'previews/index.html';missing=[s for s in re.findall(r'(?:src|href)="([^"]+)"',p.read_text()) if not (p.parent/s).resolve().is_file()];ck('review links exist',not missing,missing)
files=['models/checkpoints/mantis_lux_exterior_v04.blend','models/turret_detail_v04.blend','exports/mantis_lux_exterior_v04.glb','scripts/build_exterior.py','reports/SPEC.md','reports/PLAN.md','reports/delivery.md','data/state.json','data/scene_manifest.json'];ck('deliverables present',all((R/p).is_file() for p in files))
m=json.loads((R/'data/input_manifest.json').read_text());changed=[p for p,h in m['runtime'].items() if not (ROOT/p).exists() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h];ck('runtime unchanged at delivery',not changed,{'count':len(m['runtime']),'changed':changed});ck('source unchanged',hashlib.sha256((ROOT/m['source']).read_bytes()).hexdigest()==m['sha256'])
hashes={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in files[:3]};out={'passed':all(c['passed'] for c in checks),'checks':checks,'sha256':hashes};(R/'data/delivery_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert out['passed']
