import sys,json,platform,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from scene_records import *
bpy.context.view_layer.update()
(RUN/'data/protected_source.json').write_text(json.dumps(snapshot(),indent=2))
info={}
for o in bpy.data.objects:
 if o.name in ['hull.upper','hull.lower','laser.mount','weapon.0.mount','weapon.1.mount','dorsal_core.base','dorsal_core.center'] or o.name.startswith('fin.') or o.get('module')=='ext_entry':
  info[o.name]={'loc':list(o.matrix_world.translation),'box':bbox(o),'matrix':[list(x) for x in o.matrix_world]}
h=bpy.data.objects['hull.upper'];samples={}
for y in range(-900,901,100):
 row={}
 for x in range(0,1301,100):
  ok,pt,no,ix=h.ray_cast(Vector((x,y,2000)),Vector((0,0,-1)))
  if ok:row[x]=round(pt.z,3)
 samples[y]=row
out={'version':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'machine':platform.machine(),'renderer':bpy.context.scene.render.engine,'addons':list(bpy.context.preferences.addons.keys()),'objects':info,'upper_samples':samples,'count':len(bpy.data.objects)}
(RUN/'data/probe.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
