from pathlib import Path
import json,hashlib,re
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
checks=[]
def ck(n,ok,detail=None):checks.append({'name':n,'passed':bool(ok),'detail':detail})
for file in ['data/check_reopen.json','data/export_check.json','data/visual_review.json','data/hub_reopen.json']:
 d=json.loads((R/file).read_text());ck(file,d['passed'])
refs=re.findall(r'(?:href|src)="(\.\./[^"#]+)"',(R/'previews/index.html').read_text());missing=[ref for ref in refs if not (R/'previews'/ref).resolve().exists()];ck('review links exist',not missing,missing)
required=['reports/SPEC.md','reports/PLAN.md','reports/RECOVERY.md','reports/delivery.md','data/scene_manifest.json','data/state.json','scripts/build_interior.py','scripts/check_interior.py','scripts/render_interior.py','models/checkpoints/mantis_lux_v03_review.blend','exports/mantis_lux_blockout.glb']
ck('deliverables present',all((R/f).is_file() for f in required))
meta=json.loads((R/'data/input_manifest.json').read_text());changed=[]
for row in meta['sources']+meta['protected']:
 p=Path(row['path']);p=p if p.is_absolute() else ROOT/p
 if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:changed.append(str(p))
ck('frozen source and both projects unchanged after delivery',not changed,{'protected_count':len(meta['protected']),'changed':changed})
files=['models/vertical_hub_v03.blend','models/checkpoints/mantis_lux_v03_review.blend','exports/mantis_lux_blockout.glb'];hashes={f:hashlib.sha256((R/f).read_bytes()).hexdigest() for f in files}
result={'passed':all(c['passed'] for c in checks),'checks':checks,'sha256':hashes};(R/'data/delivery_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed']
