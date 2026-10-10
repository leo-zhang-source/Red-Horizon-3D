import json,hashlib,re
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
checks=[]
def ck(n,p,d=None):checks.append({'name':n,'passed':bool(p),'detail':d})
for n in ['check_reopen','module_check','visual_review','export_check']:ck(n,json.loads((R/'data'/f'{n}.json').read_text())['passed'])
links=re.findall(r'(?:src|href)="([^"#]+)"',(R/'previews/index.html').read_text());missing=[s for s in links if not (R/'previews'/s).is_file()];ck('preview links',not missing,missing)
files=['models/checkpoints/mantis_lux_exterior_v06.blend','models/propulsion_assembly_v06.blend','exports/mantis_lux_exterior_v06.glb'];hashes={n:hashlib.sha256((R/n).read_bytes()).hexdigest() for n in files};ck('deliverables',len(hashes)==3)
src=json.loads((R/'data/input.json').read_text());ck('source remains readonly',hashlib.sha256((ROOT/src['path']).read_bytes()).hexdigest()==src['sha256'])
runtime=json.loads((R/'data/runtime_hashes.json').read_text());bad=[n for n,h in runtime.items() if not (ROOT/n).is_file() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h];ck('runtime unchanged',not bad,{'count':len(runtime),'bad':bad})
result={'passed':all(c['passed'] for c in checks),'checks':checks,'sha256':hashes};(R/'data/delivery_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed']
