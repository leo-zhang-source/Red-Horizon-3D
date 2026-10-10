import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
B=Path(__file__).resolve().parents[1];ref=json.loads((B/'data/blender_pose_reference.json').read_text());reports=[]
bpy.ops.wm.open_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));bpy.context.scene.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();static={}
for o in bpy.data.objects:
 if o.name.startswith(('Robot_','CTRL_Robot','EXP_','RIG_')) or o.type not in {'MESH','CURVE','FONT'}:continue
 e=o.evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices]
 if vs:static[o.name]={'min':[min(v[k] for v in vs) for k in range(3)],'max':[max(v[k] for v in vs) for k in range(3)],'materials':sorted({m.materials[p.material_index].name for p in m.polygons if p.material_index<len(m.materials) and m.materials[p.material_index]})}
 e.to_mesh_clear()
for fn in ['RobotArm_ARES_Service_v09.glb','Red_Horizon_ARES07_Aircraft_v09.glb']:
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(B/'models'/fn),bone_heuristic='BLENDER');rigs=[o for o in s.objects if o.type=='ARMATURE'];assert len(rigs)==1;rig=rigs[0];assert len(rig.data.bones)==32;assert 'SOCKET_FX_EngineContact' in rig.data.bones
 actions=list(bpy.data.actions);r={'file':fn,'rig':rig.name,'objects':len(s.objects),'bones':len(rig.data.bones),'actions':[a.name for a in actions],'clips':{},'root_object_identity_error':max(abs(rig.matrix_world[i][j]-Matrix.Identity(4)[i][j]) for i in range(4) for j in range(4))}
 assert r['root_object_identity_error']<1e-5
 rig.animation_data_create()
 for name,frames in ref.items():
  aa=[a for a in actions if a.name==name or a.name.startswith(name+'_')];assert len(aa)==1,(name,[a.name for a in actions]);a=aa[0];rig.animation_data.action=a
  if a.slots:rig.animation_data.action_slot=a.slots[0]
  errors=[]
  for f,bones in frames.items():
   s.frame_set(int(f)-1);bpy.context.view_layer.update();error=max(((rig.matrix_world@rig.pose.bones[n].matrix).translation-Vector(v['position'])).length for n,v in bones.items());errors.append(error)
  r['clips'][name]={'max_bone_world_position_error_m':max(errors),'samples':len(errors),'import_frame_range':list(a.frame_range)};assert max(errors)<.001,(fn,name,max(errors))
 if fn.startswith('Red_Horizon'):
  rig.animation_data.action=None;s.frame_set(0);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();maxerr=0;missing=[];matfail=[]
  for n,v in static.items():
   o=bpy.data.objects.get(n)
   if not o:missing.append(n);continue
   e=o.evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices];mats=sorted({m.materials[p.material_index].name for p in m.polygons if p.material_index<len(m.materials) and m.materials[p.material_index]});e.to_mesh_clear()
   if not vs:missing.append(n);continue
   for k in range(3):maxerr=max(maxerr,abs(min(w[k] for w in vs)-v['min'][k]),abs(max(w[k] for w in vs)-v['max'][k]))
   if mats!=v['materials']:matfail.append({'object':n,'source':v['materials'],'imported':mats})
  r['static_check']={'objects':len(static),'missing':missing,'max_world_bbox_error_m':maxerr,'material_assignment_errors':matfail};assert not missing and maxerr<=.001 and not matfail,(missing,maxerr,matfail[:3])
 reports.append(r);print('ROUNDTRIP_PASS',fn,r['clips'],r.get('static_check',{}).get('max_world_bbox_error_m'),flush=True)
(B/'data/glb_roundtrip_validation.json').write_text(json.dumps(reports,indent=2))
