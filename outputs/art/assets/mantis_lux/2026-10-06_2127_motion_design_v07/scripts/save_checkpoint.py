import sys,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record
assert json.loads((RUN/'data/check_r2.json').read_text())['passed']
assert json.loads((RUN/'data/visual_review.json').read_text())['passed']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/mechanical_design_candidate.blend'));bpy.context.view_layer.update()
(RUN/'data/candidate_new_fingerprints.json').write_text(json.dumps({o.name:object_record(o) for o in bpy.data.objects if o.name.startswith('design.')},indent=2))
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D' and screen.name!='Modeling':
   v=area.spaces.active;v.region_3d.view_rotation=bpy.data.objects['V06_stern'].rotation_euler.to_quaternion();v.region_3d.view_location=(0,-80,30);v.region_3d.view_distance=2900
t=time.monotonic();p=RUN/'models/checkpoints/mantis_lux_mechanical_design_v07.blend';save(p)
(RUN/'data/save_stats.json').write_text(json.dumps({'seconds':time.monotonic()-t,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()},indent=2))
