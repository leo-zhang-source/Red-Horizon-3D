import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_runtime import *
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage2_rig.blend'));s=bpy.context.scene;rig=bpy.data.objects['RIG_RobotArm'];ex=bpy.data.collections['EXPORT_RobotArm']
set_source(WORK)
for k in ['Shoulder','Elbow']:rig[f'hydraulic_{k}_length']=(bpy.data.objects[f'Robot_{k}Hydraulic_BasePin'].matrix_world.translation-bpy.data.objects[f'Robot_{k}Hydraulic_RodPin'].matrix_world.translation).length
set_source(FOLD);bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for i in range(3):
 for k in range(6):
  m=hose_path(i,k/5);b=rig.data.edit_bones.new(f'HOSE_{i}_{k}');b.head=m.translation;b.tail=m@Vector((0,.12,0));b.align_roll(m.to_3x3()@Vector((0,0,1)));b.parent=rig.data.edit_bones['Root']
bpy.ops.object.mode_set(mode='OBJECT');data=[]
for i in range(3):
 original=bpy.data.objects['Robot_HydraulicHose'+(['','.001','.002'][i])];radius=original.data.bevel_depth;verts=[];faces=[]
 for j in range(41):
  frame=hose_path(i,j/40)
  for k in range(12):verts.append(frame@Vector((radius*math.cos(2*math.pi*k/12),0,radius*math.sin(2*math.pi*k/12))))
 for j in range(40):
  for k in range(12):faces.append((j*12+k,j*12+(k+1)%12,(j+1)*12+(k+1)%12,(j+1)*12+k))
 faces.extend([tuple(range(11,-1,-1)),tuple(range(480,492))]);mesh=bpy.data.meshes.new(f'Hose_{i}_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
 for mat in original.data.materials:mesh.materials.append(mat)
 for p in mesh.polygons:p.use_smooth=len(p.vertices)==4
 o=bpy.data.objects.new(f'EXP_Robot_HydraulicHose_{i}',mesh);ex.objects.link(o);o.parent=rig;groups=[o.vertex_groups.new(name=f'HOSE_{i}_{k}') for k in range(6)]
 for j in range(41):
  q=j/40*5;lo=min(4,int(q));u=q-lo;indices=list(range(j*12,j*12+12))
  if 1-u>1e-8:groups[lo].add(indices,1-u,'REPLACE')
  if u>1e-8:groups[lo+1].add(indices,u,'REPLACE')
 mod=o.modifiers.new('Six bone flexible hose','ARMATURE');mod.object=rig;o['source_curve']=original.name;o['ring_count']=41
 assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in mesh.vertices)
 data.append({'object':o.name,'source_curve':original.name,'bones':[g.name for g in groups],'radius':radius,'vertices':len(verts),'max_weight_error':max(abs(sum(g.weight for g in v.groups)-1) for v in mesh.vertices)})
# Check every transition sample before animation authoring. Cylinder constraints are read only author inputs.
checks=[];collisions=[]
major=[bpy.data.objects[f'EXP_Robot_Pivot_{i}'] for i in range(4)]+[bpy.data.objects[f'EXP_Robot_Joint_{i}_GearCase'] for i in range(4)]+[bpy.data.objects[f'EXP_Robot_ArmSegment_{i}'] for i in range(4)]+[bpy.data.objects[f'EXP_Robot_Joint_{i}_RearBearing'] for i in range(4)]
for f in range(73):
 t=f/72;set_source([a*(1-t)+b*t for a,b in zip(FOLD,WORK)]);sync_rig(rig);r=attachment_metrics(rig);r['sample']=f;checks.append(r);dg=bpy.context.evaluated_depsgraph_get()
 for h in r['hoses']:assert max(h['endpoint_error_m'])<=.01,(f,h)
 for h in r['hydraulics']:assert h['overlap_m']>=.08 and h['closed_end_clearance_m']>=0 and h['aim_direction_error']<1e-5,(f,h)
 for i in range(3):
  e=bpy.data.objects[f'EXP_Robot_HydraulicHose_{i}'].evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices];ps=[list(p.vertices) for p in m.polygons if min(p.vertices)>=36 and max(p.vertices)<456];tree=BVHTree.FromPolygons(vs,ps);e.to_mesh_clear()
  for o in major:
   e=o.evaluated_get(dg);m=e.to_mesh();other=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);e.to_mesh_clear()
   if tree.overlap(other):collisions.append({'sample':f,'hose':i,'body':o.name})
assert not collisions,collisions[:20]
set_source(FOLD);sync_rig(rig)
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
rig['milestone_attachments']='PASS';bpy.context.preferences.filepaths.save_version=0
(B/'data/attachment_validation.json').write_text(json.dumps({'hoses':data,'checks':checks,'major_shell_collisions':collisions,'collision_method':'BVH evaluated hose tube against 4 pivots, 4 gearcases and 4 arm beams; first/last 3 tube rings reserved for seated end fittings.','bone_count':len(rig.data.bones)},indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage3_attachments.blend'));print('MILESTONE_A_PASS',len(rig.data.bones),flush=True)
