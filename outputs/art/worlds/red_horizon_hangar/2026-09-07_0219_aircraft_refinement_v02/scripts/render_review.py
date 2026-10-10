import bpy,os
from mathutils import Vector
RUN_DIR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDER_DIR=os.path.join(RUN_DIR,'renders','final')
s=bpy.context.scene
s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=int(os.environ.get('RH_PERCENT','65'));s.cycles.samples=int(os.environ.get('RH_SAMPLES','24'));s.cycles.use_denoising=True
frames=[int(n) for n in os.environ.get('RH_FRAMES','1,2').split(',') if n.strip()]
for frame in frames:
 s.frame_set(frame)
 if frame==4:
  s.view_layers['Main_Scene'].use=False;s.view_layers['Layout_Review'].use=True;s.render.resolution_x=1100;s.render.resolution_y=1600
 else:s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False;s.render.resolution_x=1600;s.render.resolution_y=1000
 s.render.filepath=os.path.join(RENDER_DIR,{1:'01_Player_v02.png',2:'02_Overview_v02.png',3:'03_ControlRoom_v02.png',4:'04_Plan_v02.png',5:'05_Door_v02.png'}[frame]);bpy.ops.render.render(write_still=True)
if os.environ.get('RH_DETAIL','0')=='1':
 for marker in s.timeline_markers:marker.camera=None
 s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False;s.render.resolution_x=1600;s.render.resolution_y=1000
 for name,loc,target,lens in [('06_SideDetail_v02',(-10,-7.5,2.8),(0,0,2.25),31),('07_CanopyDetail_v02',(-3.1,-6.5,4.2),(0,-2.45,2.94),48)]:
  d=bpy.data.cameras.new(name);c=bpy.data.objects.new(name,d);s.collection.objects.link(c);c.location=loc;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;s.camera=c
  s.render.filepath=os.path.join(RENDER_DIR,name+'.png');bpy.ops.render.render(write_still=True)
print('RENDER_REVIEW_FINISHED',flush=True)
