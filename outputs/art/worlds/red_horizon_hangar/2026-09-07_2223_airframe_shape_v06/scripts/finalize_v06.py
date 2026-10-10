import bpy,json,hashlib,struct,shutil
from pathlib import Path
B=Path(__file__).resolve().parents[1];r=json.loads((B/'data/change_manifest.json').read_text());v=json.loads((B/'data/validation.json').read_text());assert v['passed']
for rel in ['reports/Revision_v06.md','data/validation.json','scripts/build_v06.py']:
 p=B/rel;t=bpy.data.texts.get(p.name) or bpy.data.texts.new(p.name);t.clear();t.write(p.read_text())
bpy.ops.wm.save_as_mainfile(filepath=r['output'])
for p in (B/'models').glob('*.blend[0-9]'):shutil.move(str(p),str(B/'backups'/p.name))
images=[]
for p in sorted((B/'renders/final').glob('*.png')):
 raw=p.read_bytes();dims=struct.unpack('>II',raw[16:24]);assert dims==(1600,1000);images.append({'path':str(p),'dimensions':dims})
assert len(images)==6
for key,*_ in r['jobs']:assert (B/'renders/preview'/(key+'_before_v05.png')).is_file()
assert hashlib.sha256(Path(r['source']).read_bytes()).hexdigest()==r['source_sha256']
(B/'data/delivery_check.json').write_text(json.dumps({'source_unchanged':True,'model_sha256':hashlib.sha256(Path(r['output']).read_bytes()).hexdigest(),'final_images':images,'comparison_previews':4},indent=2))
print('DELIVERY_VERIFIED')
