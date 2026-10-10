import sys,json,time,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record,material_record
src=json.loads((RUN/'data/input.json').read_text());t=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(ROOT/src['path']));bpy.context.view_layer.update()
d={'environment':{'version':bpy.app.version_string,'binary':bpy.app.binary_path,'open_seconds':time.monotonic()-t,'platform':platform.platform()},'objects':{},'materials':{m.name:material_record(m) for m in bpy.data.materials},'lights':{},'world':material_record(bpy.context.scene.world)}
for o in bpy.data.objects:
 rec=object_record(o);rec['visibility']=[o.hide_render,o.hide_viewport];d['objects'][o.name]=rec
 if o.type=='LIGHT':d['lights'][o.name]={'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color)}
 if o.name.startswith(('weapon.','engine','thruster','exhaust')) or (o.get('module') and any(x in o.get('module') for x in ['engine','propuls'])):print(o.name, list(o.matrix_world.translation),list(o.dimensions),o.parent.name if o.parent else None)
(RUN/'data/source_snapshot.json').write_text(json.dumps(d,indent=2))
print('MATERIALS',list(d['materials']));print('ENV',d['environment'])
