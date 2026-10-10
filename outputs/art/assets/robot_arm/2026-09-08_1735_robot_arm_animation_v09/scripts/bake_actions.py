import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from animation_design import *
bpy.ops.wm.open_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage3_attachments.blend'));s=bpy.context.scene;rig=bpy.data.objects['RIG_RobotArm'];rig.animation_data_create();checks=[];reference={};posecache={}
assert all(r['pass'] for r in json.loads((B/'data/design_collision_check.json').read_text()))
for name,count in NAMES.items():
 action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action;previous={};posecache[name]={}
 for f in range(1,count+1):
  s.frame_set(f);a=apply_design(name,f);sync_rig(rig)
  for p in rig.pose.bones:
   p.rotation_mode='QUATERNION';p.scale=(1,1,1)
   if p.name in previous and p.rotation_quaternion.dot(previous[p.name])<0:p.rotation_quaternion.negate()
   previous[p.name]=p.rotation_quaternion.copy()
   for path in ['location','rotation_quaternion','scale']:p.keyframe_insert(data_path=path,frame=f,group=p.name)
  bpy.context.view_layer.update();r=attachment_metrics(rig);r.update(clip=name,frame=f);checks.append(r)
  for h in r['hoses']:assert max(h['endpoint_error_m'])<.01,(name,f,h)
  for h in r['hydraulics']:assert h['overlap_m']>=.08 and h['closed_end_clearance_m']>=0 and h['aim_direction_error']<1e-5,(name,f,h)
  posecache[name][f]={p.name:p.matrix.copy() for p in rig.pose.bones}
  if f in {1,12,13,25,36,49,72,73,96,121,169,192,264,288}:reference.setdefault(name,{})[str(f)]={p.name:{'position':list(p.matrix.translation),'rotation_wxyz':list(p.matrix.to_quaternion())} for p in rig.pose.bones}
 for layer in action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for curve in bag.fcurves:
     for k in curve.keyframe_points:k.interpolation='LINEAR'
 action['fps']=24;action['nominal_duration_seconds']=count/24;action['baked_every_frame']=True
 print('BAKED',name,count,flush=True)
# Baked pose comparisons cover every bone, including hydraulics and hoses.
def diff(a,b):
 return {'position_m':max((a[n].translation-b[n].translation).length for n in a),'rotation_degrees':max(math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle) for n in a)}
seams={}
for n in ['Robot_Work_Loop','Robot_Maintenance_Full_OneShot']:seams[n]=diff(posecache[n][1],posecache[n][NAMES[n]])
rest={b.name:b.matrix_local.copy() for b in rig.data.bones};seams['Deploy_start_rest']=diff(posecache['Robot_Deploy_OneShot'][1],rest);seams['Retract_end_rest']=diff(posecache['Robot_Retract_OneShot'][72],rest)
for r in seams.values():assert r['position_m']<.0001 and r['rotation_degrees']<.05,r
module_errors={}
for n,offset in [('Robot_Deploy_OneShot',24),('Robot_Work_Loop',96),('Robot_Retract_OneShot',192)]:
 ds=[diff(posecache[n][f],posecache['Robot_Maintenance_Full_OneShot'][f+offset]) for f in range(1,NAMES[n]+1)];module_errors[n]={'position_m':max(r['position_m'] for r in ds),'rotation_degrees':max(r['rotation_degrees'] for r in ds)}
 assert module_errors[n]['position_m']<.0001 and module_errors[n]['rotation_degrees']<.05
contact=Vector(rig['contact_target']);socket=posecache['Robot_Deploy_OneShot'][72]['SOCKET_FX_EngineContact'].translation;contact_error=(socket-contact).length;assert contact_error<=.03
withdraw=(posecache['Robot_Retract_OneShot'][12]['SOCKET_FX_EngineContact'].translation-socket).length;assert withdraw>=.10
root_error=max(max(abs(ms['Root'][i][j]-Matrix.Identity(4)[i][j]) for i in range(4) for j in range(4)) for frames in posecache.values() for ms in frames.values());assert root_error<1e-6
(B/'data/animation_validation.json').write_text(json.dumps({'status':'PASS','clips':NAMES,'fps':24,'seams':seams,'module_full_consistency':module_errors,'contact_error_m':contact_error,'withdraw_before_large_fold_m':withdraw,'root_matrix_error':root_error,'per_frame_attachments':checks},indent=2))
(B/'data/blender_pose_reference.json').write_text(json.dumps(reference))
(B/'data/contact_events.json').write_text(json.dumps({'socket':'SOCKET_FX_EngineContact','events':[{'clip':'Robot_Work_Loop','frame':f,'time_seconds':(f-1)/24,'event':'FX_CONTACT'} for f in [25,73]]+[{'clip':'Robot_Maintenance_Full_OneShot','frame':f,'time_seconds':(f-1)/24,'event':'FX_CONTACT'} for f in [121,169]],'effects_created':False},indent=2))
rig.animation_data.action=bpy.data.actions['Robot_Maintenance_Full_OneShot'];s.frame_start=1;s.frame_end=288;s.frame_set(1);set_source(FOLD);s.render.fps=24
for f in [121,169]:s.timeline_markers.new(f'FX_CONTACT_{f}',frame=f)
rig['milestone_animation']='PASS';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));print('MILESTONE_B_POSES_PASS',seams,'contact',contact_error,'withdraw',withdraw,flush=True)
