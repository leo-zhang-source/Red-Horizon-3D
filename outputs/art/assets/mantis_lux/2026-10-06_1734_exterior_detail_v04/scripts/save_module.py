import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
bpy.ops.wm.open_mainfile(filepath=str(RUN/'models/checkpoints/mantis_lux_exterior_v04.blend'))
keep={o.name for o in bpy.data.objects if o.name.startswith(('weapon.0.','ext.weapon.0.')) or o.name in ['Key','Rim']}
for o in list(bpy.data.objects):
 if o.name not in keep:bpy.data.objects.remove(o,do_unlink=True)
bpy.data.objects['weapon.0.mount'].location=(0,0,0)
cam=camera('module.review',(200,-270,170),(0,-20,15),250);bpy.context.scene.camera=cam
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':a.spaces.active.region_3d.view_location=(0,-20,15);a.spaces.active.region_3d.view_distance=220;a.spaces.active.clip_start=.1;a.spaces.active.clip_end=1500
save(RUN/'models/turret_detail_v04.blend');print('MODULE_SAVED',len(bpy.data.objects))
