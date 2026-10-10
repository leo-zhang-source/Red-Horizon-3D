import bpy,os
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));s=bpy.context.scene;rig=bpy.data.objects['RIG_RobotArm'];rig.animation_data.action=bpy.data.actions['Robot_Maintenance_Full_OneShot']
for m in s.timeline_markers:m.camera=None
for vl in s.view_layers:vl.use=vl.name=='Main_Scene'
for c in bpy.data.collections:
 if c.name.startswith('Review_'):c.hide_render=True
s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.seed=17;s.cycles.use_animated_seed=False
s.render.resolution_x=800;s.render.resolution_y=520;s.render.resolution_percentage=100
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
for d in p.devices:d.use=d.type=='METAL'
s.cycles.device='GPU'
d=bpy.data.cameras.new('ReviewOnly_v09_Animation');cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);cam.location=(11,-5,5.7);cam.rotation_euler=(Vector((5.05,3.5,2))-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=53
for f in [1,60,96,109,121,145,169,225,288]:
 s.frame_set(f);s.camera=cam;s.render.filepath=str(B/f'renders/preview/animation_{f:03}.png');bpy.ops.render.render(write_still=True)
if os.environ.get('RH_VIDEO')=='1':
 s.render.resolution_x=480;s.render.resolution_y=312;s.cycles.samples=4;(B/'temp/blender_frames').mkdir(exist_ok=True)
 for f in range(1,289,2):
  s.frame_set(f);s.camera=cam;s.render.filepath=str(B/f'temp/blender_frames/{(f-1)//2:04}.png');bpy.ops.render.render(write_still=True)
print('ANIMATION_PREVIEW_COMPLETE',flush=True)
