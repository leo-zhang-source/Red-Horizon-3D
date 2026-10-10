import bpy,os,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];s=bpy.context.scene
for m in s.timeline_markers:m.camera=None
s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('RH_SAMPLES','32'));s.cycles.use_denoising=True;s.cycles.seed=17;s.cycles.use_animated_seed=False
s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=int(os.environ.get('RH_PERCENT','60'))
s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False
for c in bpy.data.collections:
 if c.name.startswith('Review_'):c.hide_render=True
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
for d in p.devices:d.use=d.type=='METAL'
s.cycles.device='GPU'
def cam(name,pos,target,lens):
 d=bpy.data.cameras.new(name);c=bpy.data.objects.new(name,d);s.collection.objects.link(c);c.location=pos;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;return c
jobs=[('01_Robot',cam('ReviewOnly_Robot',(10,-4.8,5.1),(5.15,3.45,1.95),58)),('02_Aircraft',bpy.data.objects['Camera_v06_01_Front_Quarter']),('03_Player',bpy.data.objects['Camera_01_Player_175cm']),('04_Robot_Joints',cam('ReviewOnly_Joints',(7.4,-1.8,4.1),(5.45,3.35,2.65),63))]
label=os.environ.get('RH_LABEL','After');folder=os.environ.get('RH_FOLDER','preview')
for key,c in jobs:
 if os.environ.get('RH_JOBS') and key not in os.environ['RH_JOBS'].split(','):continue
 s.camera=c;s.render.filepath=str(B/'renders'/folder/(key+'_'+label+'.png'));bpy.ops.render.render(write_still=True)
print('RENDER_COMPLETE',label)
