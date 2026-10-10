import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
for f in ['check_planar.json','check_additional_planar.json','visual_review.json']:assert json.loads((RUN/'data'/f).read_text())['passed']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/exterior_candidate.blend'));sc=bpy.context.scene
# Save a useful clean initial exterior view, and leave all original lights unchanged.
sc.camera=bpy.data.objects['V04_hero']
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D' and screen.name!='Modeling':
   v=area.spaces.active;v.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion();v.region_3d.view_perspective='PERSP';v.region_3d.view_distance=3000
sc.render.engine='CYCLES';sc.cycles.samples=20;sc.render.resolution_x=1600;sc.render.resolution_y=1100
start=time.monotonic();save(RUN/'models/checkpoints/mantis_lux_exterior_v04.blend');(RUN/'data/save_stats.json').write_text(json.dumps({'save_seconds':time.monotonic()-start}));print('DELIVERY_SAVED')
