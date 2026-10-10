from pathlib import Path
import json,hashlib,re,struct
R=Path(__file__).resolve().parent.parent
results={}
results['structural']=json.loads((R/'data/scene_check_review.json').read_text())['passed']
results['export_roundtrip']=json.loads((R/'data/export_check.json').read_text())['passed']
results['checkpoint_reopen']=json.loads((R/'data/checkpoint_reopen.json').read_text())['passed']
files=['01_exterior','02_top','03_rear','04_mission','05_entry','06_hangar','07_walk','08_core','09_intel']
for f in files:
 p=R/'renders/preview/p2'/f'{f}.png';raw=p.read_bytes();wh=struct.unpack('>II',raw[16:24]);results['render_'+f]=raw[:8]==b'\x89PNG\r\n\x1a\n' and wh==(1500,1100) and len(raw)>20000
html=(R/'previews/index.html').read_text()
for v in re.findall(r'(?:src|href)="(\.\./[^\"]+)"',html):results['link_'+v]=(R/'previews'/v).resolve().exists()
results['visual_record']=json.loads((R/'data/visual_review.json').read_text())['status']=='passed_for_blockout'
results['user_pending']=json.loads((R/'data/state.json').read_text())['validation']['user_acceptance']['status']=='pending'
manifest=[]
for folder in ['models','exports','reports','scripts','previews']:
 for p in (R/folder).rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':manifest.append({'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(R/'data/delivery_manifest.json').write_text(json.dumps(manifest,indent=2))
result={'passed':all(results.values()),'checks':results};(R/'data/delivery_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed']
