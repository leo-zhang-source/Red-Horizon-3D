import bpy,json,struct,hashlib
from pathlib import Path
from mathutils import Matrix
B=Path(__file__).resolve().parents[1]
assert json.loads((B/'data/baked_geometry_validation.json').read_text())['status']=='PASS'
bpy.ops.wm.open_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));s=bpy.context.scene;s.frame_set(1);rig=bpy.data.objects['RIG_RobotArm'];ex=bpy.data.collections['EXPORT_RobotArm'];author=bpy.data.collections['AUTHOR_RobotArm']
assert all(o.type in {'MESH','ARMATURE'} for o in ex.objects)
assert not any(o.constraints for o in ex.objects)
assert not any(p.constraints for p in rig.pose.bones)
assert not any(o.animation_data and o.animation_data.drivers for o in ex.objects)
# Freeze and record all existing non-robot objects without modifying the saved master.
source=json.loads((B/'data/source_static.json').read_text());maxerr=0;material_errors=[]
for n,r in source.items():
 o=bpy.data.objects[n];maxerr=max(maxerr,max(abs(o.matrix_world[i][j]-r['matrix'][i][j]) for i in range(4) for j in range(4)))
 mats=[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []
 if mats!=r['materials']:material_errors.append(n)
assert maxerr<=.001 and not material_errors,(maxerr,material_errors)
options={'export_format':'GLB','use_selection':True,'export_animations':True,'export_animation_mode':'ACTIONS','export_anim_single_armature':True,'export_force_sampling':True,'export_frame_step':1,'export_frame_range':False,'export_anim_slide_to_zero':True,'export_optimize_animation_size':False,'export_rest_position_armature':True,'export_current_frame':True,'export_reset_pose_bones':True,'export_skins':True,'export_def_bones':False,'export_apply':True,'export_yup':True,'export_extras':True,'export_cameras':True,'export_lights':True,'export_merge_animation':'ACTION'}
outputs=[]
for stem,full in [('RobotArm_ARES_Service_v09',False),('Red_Horizon_ARES07_Aircraft_v09',True)]:
 bpy.ops.object.select_all(action='DESELECT')
 target=[o for o in s.objects if o not in list(author.objects)] if full else list(ex.objects)
 for o in target:o.hide_set(False);o.select_set(True)
 bpy.context.view_layer.objects.active=rig;s.frame_set(1)
 path=B/f'models/{stem}.glb';bpy.ops.export_scene.gltf(filepath=str(path),**options)
 raw=path.read_bytes();jlen=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+jlen]);names=[a['name'] for a in j.get('animations',[])];assert set(names)=={'Robot_Deploy_OneShot','Robot_Work_Loop','Robot_Retract_OneShot','Robot_Maintenance_Full_OneShot'},names
 assert len(j.get('skins',[]))>=1;assert any(n.get('name')=='SOCKET_FX_EngineContact' for n in j['nodes'])
 outputs.append({'file':path.name,'nodes':len(j['nodes']),'meshes':len(j['meshes']),'animations':names,'skins':len(j['skins'])});print('GLB_EXPORTED',outputs[-1],flush=True)
(B/'data/export_settings.json').write_text(json.dumps({'settings':options,'outputs':outputs,'static_world_matrix_max_error_m':maxerr,'static_material_assignment_errors':material_errors,'export_runtime_dependencies':[]},indent=2))
