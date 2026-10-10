import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record
assert json.loads((RUN/'data/check_r1.json').read_text())['passed']
assert json.loads((RUN/'data/visual_review.json').read_text())['passed']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/candidate.blend'));t=time.monotonic();save(RUN/'models/checkpoints/mantis_lux_exterior_v05.blend');duration=time.monotonic()-t
bpy.context.view_layer.update();expected={o.name:object_record(o) for o in bpy.data.objects if o.name.startswith('next.')}
(RUN/'data/module_expected.json').write_text(json.dumps(expected,indent=2))
for o in list(bpy.data.objects):
 if not o.name.startswith('next.') and o.name not in ['Key','Rim','V05_stern']:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.scene.camera=bpy.data.objects['V05_stern'];save(RUN/'models/propulsion_assembly_v05.blend')
(RUN/'data/save_stats.json').write_text(json.dumps({'full_save_seconds':duration,'standalone_objects':len(bpy.data.objects),'coordinates':'Standalone module preserves ship-relative world positions for direct reassembly.'},indent=2))
