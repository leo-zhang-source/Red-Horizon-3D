import json,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());d=json.loads((R/'data/dispatch.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x in d['inputs']+[d['contract']]:assert sha(ROOT/x['path'])==x['sha256'],x['path']
src=ROOT/d['source']['path'];dst=R/d['checkpoint_relative_path'];assert not dst.exists();shutil.copyfile(src,dst);assert sha(src)==sha(dst)==d['source']['sha256']
result={'source':d['source'],'destination':{'path':str(dst.relative_to(ROOT)),'sha256':sha(dst)},'byte_identical':True,'blender_resave':False,'scope':'A1739 local blockout acceptance of P13 base05 outer cap and outer.1 lower adaptation; C32 protected regressions. Inherited carrier05 technical scope retained. Entire context/final/user acceptance excluded.'};(R/'data/checkpoint_copy.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
