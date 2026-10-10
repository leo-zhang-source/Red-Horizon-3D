import sys, time, platform, subprocess, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from snapshot import *
t=time.monotonic();meta=json.loads((RUN/'data/input.json').read_text())
assert hashlib.sha256((ROOT/meta['path']).read_bytes()).hexdigest()==meta['sha256']=='a052ad3da2686bdf2bef557c763c5b9e51bb593930d994c2012a626cbda4988a'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/meta['path']));bpy.context.view_layer.update()
def record(o):
 d=object_record(o);d['visibility']=[o.hide_render,o.hide_viewport]
 if o.type=='CAMERA':d['camera']={k:getattr(o.data,k) for k in ['type','lens','ortho_scale','clip_start','clip_end']}
 if o.type=='LIGHT':d['light']={'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'angle':getattr(o.data,'angle',None)}
 return d
anchors={}
for o in bpy.data.objects:
 if o.name.startswith(('laser.','ext.laser.','weapon.0.','weapon.1.','ext.weapon.','ext.radiator.','ext.belly_service.','next.drive.')):
  points=[o.matrix_world@Vector(p) for p in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation]
  anchors[o.name]={'location':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'parent':o.parent.name if o.parent else None,'local':list(o.location),'rotation':list(o.rotation_euler),'bounds':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'properties':{k:str(v) for k,v in o.items()},'matrix':[list(row) for row in o.matrix_world]}
r={'environment':{'version':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'cpu':subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),'memory_bytes':subprocess.check_output(['sysctl','-n','hw.memsize'],text=True).strip(),'addons':list(bpy.context.preferences.addons.keys()),'renderer':bpy.context.scene.render.engine,'cycles_device':bpy.context.scene.cycles.device,'open_and_probe_seconds':time.monotonic()-t},'objects':{o.name:record(o) for o in bpy.data.objects},'materials':{m.name:material_record(m) for m in bpy.data.materials},'world':material_record(bpy.context.scene.world)}
(RUN/'data/source_snapshot.json').write_text(json.dumps(r,indent=2));(RUN/'data/anchors.json').write_text(json.dumps(anchors,indent=2))
print(json.dumps(r['environment'],indent=2));print('SOURCE_OBJECTS',len(r['objects']));print('RELEVANT_ANCHORS',len(anchors))
for n,a in anchors.items():
 if n.startswith(('laser.','weapon.0.','ext.radiator.','ext.belly_service.')) and not any(k in n for k in ['vane','bolt','blade']):print(n, a['location'],a['dimensions'],a['properties'])
