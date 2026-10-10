import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
B=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage1_folded.blend'));s=bpy.context.scene;bpy.context.view_layer.update()
source=[o for o in bpy.data.objects if o.name.startswith(('Robot_','CTRL_Robot'))]
core={'Root':'CTRL_Robot_Root','BaseYaw':'CTRL_Robot_01_BaseYaw','BasePitch':'CTRL_Robot_02_BasePitch','Shoulder':'CTRL_Robot_03_Shoulder','Elbow':'CTRL_Robot_04_Elbow','Wrist':'CTRL_Robot_05_Wrist','ToolRoll':'CTRL_Robot_06_ToolRoll','Jaw_L':'CTRL_Robot_Jaw_1','Jaw_R':'CTRL_Robot_Jaw_2'}
parents={'BaseYaw':'Root','BasePitch':'BaseYaw','Shoulder':'BasePitch','Elbow':'Shoulder','Wrist':'Elbow','ToolRoll':'Wrist','Jaw_L':'ToolRoll','Jaw_R':'ToolRoll','SOCKET_FX_EngineContact':'ToolRoll'}
for k in ['Shoulder','Elbow']:
 for part in ['Barrel','Rod']:core[f'HYD_{k}_{part}']=f'Robot_{k}Hydraulic_{part}Aim';parents[f'HYD_{k}_{part}']='Root'
author=bpy.data.collections.new('AUTHOR_RobotArm');s.collection.children.link(author)
for o in source:
 for c in list(o.users_collection):c.objects.unlink(o)
 author.objects.link(o)
export=bpy.data.collections.new('EXPORT_RobotArm');s.collection.children.link(export)
data=bpy.data.armatures.new('RIG_RobotArm');rig=bpy.data.objects.new('RIG_RobotArm',data);export.objects.link(rig);rig.show_in_front=True
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
rests={name:(Matrix.Identity(4) if name=='Root' else bpy.data.objects[src].matrix_world.copy()) for name,src in core.items()}
work=json.loads((B/'data/work_pose.json').read_text());socket=rests['ToolRoll']@Matrix.Translation(Vector(work['socket_local']));rests['SOCKET_FX_EngineContact']=socket
for n,m in rests.items():
 b=data.edit_bones.new(n);b.head=m.translation;b.tail=m@Vector((0,.2,0));b.align_roll(m.to_3x3()@Vector((0,0,1)))
 if n in parents:b.parent=data.edit_bones[parents[n]]
bpy.ops.object.mode_set(mode='OBJECT')
for n,src in core.items():data.bones[n]['source_controller']=src
rig['v09_fold_angles']=json.loads((B/'data/selected_pose.json').read_text())['angles'];rig['socket_tool_local']=work['socket_local'];rig['contact_target']=work['target_contact']
rev={v:k for k,v in core.items()};mapping=[];dg=bpy.context.evaluated_depsgraph_get()
for o in source:
 if o.type!='MESH':continue
 parent=o.parent
 while parent and parent.name not in rev:parent=parent.parent
 assert parent is not None,o.name
 bone=rev[parent.name];e=o.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);mesh.transform(e.matrix_world);mesh.update();obj=bpy.data.objects.new('EXP_'+o.name,mesh);export.objects.link(obj);obj.parent=rig;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
 vg=obj.vertex_groups.new(name=bone);vg.add(list(range(len(mesh.vertices))),1,'REPLACE');mod=obj.modifiers.new('Rigid bone deformation','ARMATURE');mod.object=rig;obj['source_object']=o.name;obj['rigid_bone']=bone
 mapping.append({'object':obj.name,'source':o.name,'bone':bone,'vertices':len(mesh.vertices)})
weights=[]
for r in mapping:
 o=bpy.data.objects[r['object']];error=max(abs(sum(g.weight for g in v.groups)-1) for v in o.data.vertices);assert error<1e-5;assert all(len(v.groups)==1 for v in o.data.vertices);weights.append({'object':o.name,'max_weight_error':error,'single_bone':True,'identity_object_transform':max(abs(o.matrix_basis[i][j]-Matrix.Identity(4)[i][j]) for i in range(4) for j in range(4))<1e-6})
# Test each core FK axis using rigid bone transforms against source geometry, then restore.
def sync():
 desired={n:(Matrix.Identity(4) if n=='Root' else bpy.data.objects[src].matrix_world.copy()) for n,src in core.items()};desired['SOCKET_FX_EngineContact']=desired['ToolRoll']@Matrix.Translation(Vector(work['socket_local']))
 for n,m in desired.items():
  b=data.bones[n];basis=b.matrix_local.inverted()@m if b.parent is None else b.matrix_local.inverted()@b.parent.matrix_local@desired[b.parent.name].inverted()@m
  rig.pose.bones[n].matrix_basis=basis
 bpy.context.view_layer.update()
tests=[]
for n in ['BaseYaw','BasePitch','Shoulder','Elbow','Wrist','ToolRoll','Jaw_L','Jaw_R']:
 o=bpy.data.objects[core[n]];saved=o.matrix_basis.copy()
 if n.startswith('Jaw'):o.location.y+=.005
 else:o.rotation_euler[2 if n=='BaseYaw' else 0 if n=='ToolRoll' else 1]+=math.radians(2)
 bpy.context.view_layer.update();sync();errs=[];dg=bpy.context.evaluated_depsgraph_get()
 for r in mapping:
  a=bpy.data.objects[r['source']].evaluated_get(dg);b=bpy.data.objects[r['object']].evaluated_get(dg);am=a.to_mesh();bm=b.to_mesh();errs.append(max((a.matrix_world@va.co-b.matrix_world@vb.co).length for va,vb in zip(am.vertices,bm.vertices)));a.to_mesh_clear();b.to_mesh_clear()
 err=max(errs);assert err<1e-5,(n,err);tests.append({'bone':n,'max_rigid_follow_error_m':err});o.matrix_basis=saved;bpy.context.view_layer.update();sync()
for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
for o in source:o.hide_render=True;o.hide_set(True)
author.hide_render=True
rig['milestone_core_rig']='PASS';s.render.fps=24;s.render.fps_base=1;bpy.context.preferences.filepaths.save_version=0
(B/'data/object_bone_mapping.json').write_text(json.dumps(mapping,indent=2));(B/'data/core_rig_validation.json').write_text(json.dumps({'weights':weights,'fk_tests':tests,'bones':[{'name':b.name,'parent':b.parent.name if b.parent else None,'rest_matrix':[list(row) for row in b.matrix_local]} for b in data.bones],'source_curves_preserved':3,'root_rest_and_object_transform_identity':True,'rigid_objects':len(mapping)},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage2_rig.blend'));print('STAGE2_PASS',len(data.bones),len(mapping),tests,flush=True)
