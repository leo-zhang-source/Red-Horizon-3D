import bpy,os,math
RUN_DIR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL_DIR=os.path.join(RUN_DIR,'renders','final')
PREVIEW_DIR=os.path.join(RUN_DIR,'renders','preview')
s=bpy.context.scene
for marker in s.timeline_markers:marker.camera=None
s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('RH_SAMPLES','48'));s.cycles.use_denoising=True;s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=int(os.environ.get('RH_PERCENT','100'))
s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False
jobs={'1':('Camera_01_Player_175cm','01_Player_v03.png'),'2':('Camera_02_Elevated_Layout','02_Overview_v03.png'),'8':('Camera_08_Door_Clearance_v03','08_Door_Clearance_v03.png'),'9':('Camera_09_Stair_Fix_v03','09_Stair_Fix_v03.png')}
# Render-only dimension annotation; the saved clearance box stays hide_render=True.
annotations=[]
def annotate():
 m=bpy.data.materials.new('ReviewOnly | dimension cyan');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.025,.6,.7,1);p.inputs['Emission Color'].default_value=(.025,.6,.7,1);p.inputs['Emission Strength'].default_value=1
 def line(name,pts):
  d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=.009;d.bevel_resolution=1;sp=d.splines.new('POLY');sp.points.add(len(pts)-1)
  for p,co in zip(sp.points,pts):p.co=(*co,1)
  o=bpy.data.objects.new(name,d);s.collection.objects.link(o);d.materials.append(m);annotations.append(o)
 def label(body,loc,size):
  d=bpy.data.curves.new('ReviewOnly_Label','FONT');d.body=body;d.align_x='CENTER';d.size=size;d.extrude=0
  o=bpy.data.objects.new('ReviewOnly_'+body,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(math.pi/2,0,math.pi);d.materials.append(m);annotations.append(o)
 y=-25.45
 line('ReviewOnly_Width',[(-6.5,y,7),(6.5,y,7)])
 for x in (-6.5,6.5):line('ReviewOnly_EndTick',[(x,y,6.84),(x,y,7.16)])
 line('ReviewOnly_Height',[(6.5,y,.02),(6.5,y,7)])
 line('ReviewOnly_FootTick',[(6.33,y,.025),(6.67,y,.025)])
 label('13 m CLEAR',(0,y+.025,6.54),.31)
 label('7 m',(7.10,y+.025,3.25),.32)
 label('LOWEST PANEL  7.49 m',(0,y+.025,7.76),.23)
for k in os.environ.get('RH_JOBS','1,2,8,9').split(','):
 
 if k=='8':annotate()
 cam,file=jobs[k];s.camera=bpy.data.objects[cam];s.render.filepath=os.path.join(PREVIEW_DIR,'preview_'+file) if os.environ.get('RH_PREVIEW') else os.path.join(FINAL_DIR,file);bpy.ops.render.render(write_still=True)
 for o in annotations:bpy.data.objects.remove(o,do_unlink=True)
 annotations.clear()
print('RENDERS_COMPLETE',flush=True)
