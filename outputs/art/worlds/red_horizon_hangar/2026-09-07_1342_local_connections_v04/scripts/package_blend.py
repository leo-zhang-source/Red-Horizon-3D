import bpy,json
from mathutils import Vector
from pathlib import Path
B=Path(__file__).resolve().parents[1];a=json.loads((B/'data/geometry_audit.json').read_text());assert a['passed']
for rel in ['reports/v04_检查报告.md','data/change_manifest.json','data/geometry_audit.json','scripts/render_v04.py','scripts/audit_v04.py']:
 txt=bpy.data.texts.get('v04_'+Path(rel).name) or bpy.data.texts.new('v04_'+Path(rel).name);txt.clear();txt.write((B/rel).read_text())
s=bpy.context.scene;s['v04_Audit']='PASS: 8 unwanted-intersection pairs; grounded chocks; mount screen; immutable v03 door/stair/camera/light assets.'
r=json.loads((B/'data/change_manifest.json').read_text())
for key,loc,target,lens in r['jobs']:
 c=bpy.data.objects['Camera_v04_'+key];c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
t=bpy.data.texts.get('build_v04.py');t.clear();t.write((B/'scripts/build_v04.py').read_text())
s.frame_set(1);s.camera=bpy.data.objects['Camera_01_Player_175cm']
bpy.ops.wm.save_as_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v04.blend'))
backup=B/'models/Red_Horizon_ARES07_Aircraft_v04.blend1'
if backup.exists():backup.replace(B/'backups/Red_Horizon_ARES07_Aircraft_v04_before_package.blend1')
print('PACKAGED',flush=True)
