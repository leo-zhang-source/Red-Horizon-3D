import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record
assert json.loads((RUN/'data/check_r0.json').read_text())['passed']
assert json.loads((RUN/'data/visual_review.json').read_text())['passed']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/candidate.blend'))
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D' and screen.name!='Modeling':
   v=area.spaces.active;v.region_3d.view_rotation=bpy.data.objects['V06_bow'].rotation_euler.to_quaternion();v.region_3d.view_location=(0,0,45);v.region_3d.view_distance=2900
t=time.monotonic();save(RUN/'models/checkpoints/mantis_lux_exterior_v06.blend');duration=time.monotonic()-t
bpy.context.view_layer.update();expected={o.name:object_record(o) for o in bpy.data.objects if o.name.startswith('next.')}
(RUN/'data/module_expected.json').write_text(json.dumps(expected,indent=2))
for o in list(bpy.data.objects):
 if not o.name.startswith('next.') and o.name not in ['Key','Rim','V06_drive_detail']:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.scene.camera=bpy.data.objects['V06_drive_detail'];save(RUN/'models/propulsion_assembly_v06.blend')
(RUN/'data/save_stats.json').write_text(json.dumps({'full_save_seconds':duration,'standalone_objects':len(bpy.data.objects),'coordinates':'Standalone module preserves ship-relative world positions for direct reassembly.'},indent=2))
