import bpy,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1]
def attach(o,p):
 bpy.context.view_layer.update();w=o.matrix_world.copy();o.parent=p;o.matrix_world=w;bpy.context.view_layer.update()
c=bpy.data.objects.get('CTRL_Crane_WinchSpin')
if not c:
 w=bpy.data.objects['Crane_WinchDrum'];c=bpy.data.objects.new('CTRL_Crane_WinchSpin',None);bpy.data.collections['Animation_Controls'].objects.link(c);c.empty_display_type='ARROWS';c.empty_display_size=.22;c.location=w.matrix_world.translation;c['motion_axis']='X';c['role']='Independent winch rotation';c.hide_render=True;c.lock_rotation=(False,True,True);c.lock_location=(True,True,True);c.lock_scale=(True,True,True);bpy.context.view_layer.update();attach(c,bpy.data.objects['CTRL_Crane_TrolleyTravel']);attach(w,c)
attach(bpy.data.objects['Rear_PersonnelDoor_Inset'],bpy.data.objects['CTRL_Rear_PersonnelDoor_Hinge'])
for name,pos,target,lens in [('Camera_v08_Robot',(10,-4.8,5.1),(5.15,3.45,1.95),58),('Camera_v08_Robot_Joints',(7.4,-1.8,4.1),(5.45,3.35,2.65),63)]:
 if name not in bpy.data.objects:
  d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
m=json.loads((B/'data/build_manifest.json').read_text());m['controls']=[{'name':o.name,'parent':o.parent.name if o.parent else None,'axis':o.get('motion_axis'),'note':o.get('role')} for o in bpy.data.collections['Animation_Controls'].objects];m['final_objects']=len(bpy.data.objects);(B/'data/build_manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v08.blend'));print('FINALIZED')
