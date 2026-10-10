"""One read-only local-Euler pose method on the unchanged B38 candidate. Never save."""
from pathlib import Path
import sys,json,hashlib,math,time,traceback,resource,platform
sys.dont_write_bytecode=True
import bpy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38'
sys.path.insert(0,str(B38/'scripts'));from scene_records import snapshot
sys.path.insert(0,str(RUN/'scripts'));from ideal_reference import transform,apply,difference,metric
T=time.monotonic();D=json.loads((RUN/'data/dispatch.json').read_text());P=json.loads((B38/'data/dispatch.json').read_text());M=json.loads((ROOT/P['module_manifest']['path']).read_text());owned=M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids'];protected=M['protected_non_target_ids'];candidate=ROOT/D['protected_candidate']['path']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def write(name,data):
 with (RUN/'data'/name).open('x') as f:json.dump(data,f,separators=(',',':'),allow_nan=False)
def matrix(m):return [list(r) for r in m]
def channels(o):return {'rotation_mode':o.rotation_mode,'rotation_euler':list(o.rotation_euler),'rotation_quaternion':list(o.rotation_quaternion),'rotation_axis_angle':list(o.rotation_axis_angle),'location':list(o.location),'scale':list(o.scale),'delta_location':list(o.delta_location),'delta_rotation_euler':list(o.delta_rotation_euler),'delta_rotation_quaternion':list(o.delta_rotation_quaternion),'delta_scale':list(o.delta_scale),'parent':o.parent.name if o.parent else None,'parent_inverse':matrix(o.matrix_parent_inverse),'basis':matrix(o.matrix_basis),'world':matrix(o.matrix_world)}
def actual(n,dg):
 o=bpy.data.objects[n];e=o.evaluated_get(dg);r={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':matrix(o.matrix_world),'evaluated_matrix':matrix(e.matrix_world)}
 if o.type=='MESH':
  mesh=e.to_mesh()
  try:
   mesh.calc_loop_triangles();r.update(local_vertices=[list(v.co) for v in mesh.vertices],world_vertices=[list(e.matrix_world@v.co) for v in mesh.vertices],triangles=[list(t.vertices) for t in mesh.loop_triangles])
  finally:e.to_mesh_clear()
 else:r['world_origin']=list(e.matrix_world.translation)
 return r
errors=[];records=[];root_records=[];pose_index=[];pre=None;original_channels={};neutral={};summary={};restored=False
try:
 assert Path(bpy.data.filepath).resolve()==candidate.resolve(),'Unexpected candidate'
 assert sha(candidate)==D['protected_candidate']['sha256'],'Candidate SHA mismatch'
 assert not (RUN/'data/extraction_started.json').exists(),'No rerun allowed'
 write('extraction_started.json',{'candidate':D['protected_candidate'],'method':'root local XYZ Euler channels only','time':time.time(),'model_budget':0})
 pre=snapshot();write('neutral_snapshot.json',pre)
 frozen=json.loads((B38/'data/reopened_snapshot_r3.json').read_text());assert pre==frozen,'Neutral actual snapshot differs from fixed B38 R3'
 assert len(pre['objects'])==1938 and len(owned)==25
 mount_checks=[]
 for n,expected in M['original_mounts'].items():
  actual_mount=matrix(bpy.data.objects[n].matrix_world);err=max(abs(actual_mount[i][j]-expected[i][j]) for i in range(4) for j in range(4));mount_checks.append({'object':n,'max_matrix_entry_difference':err,'passed':err<=1e-5})
 write('original_mount_checks.json',mount_checks)
 assert all(r['passed'] for r in mount_checks),'Original mount matrix gate failed'
 old=json.loads((B38/'data/actual_geometry_r3.json').read_text())['candidate']
 yaw=bpy.data.objects['B14.laser.yaw'];pitch=bpy.data.objects['B14.laser.pitch'];roots=[yaw,pitch]
 for o in roots:
  original_channels[o.name]=channels(o)
  assert o.rotation_mode=='XYZ','Chosen local Euler method requires original XYZ; no mode conversion'
  assert list(o.rotation_euler)==[0.,0.,0.] and list(o.scale)==[1.,1.,1.]
  assert not o.constraints and not o.animation_data,'No animation/constraint method ambiguity'
  assert list(o.delta_location)==[0.,0.,0.] and list(o.delta_rotation_euler)==[0.,0.,0.] and list(o.delta_scale)==[1.,1.,1.]
  assert matrix(o.matrix_parent_inverse)==[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]]
 # These are exact properties already recorded in frozen R3, not fitted to results.
 assert list(yaw.location)==[0.,0.,21.739795684814453]
 assert list(pitch.location)==[0.,37.,31.5]
 assert list(yaw.matrix_world.translation)==[0.,-789.,84.5]
 assert list(pitch.matrix_world.translation)==[0.,-752.,116.]
 write('original_root_channels.json',original_channels)
 dg=bpy.context.evaluated_depsgraph_get();neutral={n:actual(n,dg) for n in owned};write('neutral_actual.json',neutral)
 groups={}
 for n in owned:
  if n in M['roots']:continue
  groups[n]={'B14.laser.pitch':'pitch','B14.laser.yaw':'yaw','B14.laser.platform':'fixed'}[neutral[n]['parent']]
 assert {g:list(groups.values()).count(g) for g in ['pitch','yaw','fixed']}=={'pitch':13,'yaw':5,'fixed':4}
 neutral_checks=[]
 for n,g in groups.items():
  v=neutral[n];assert v['local_vertices']==old[n]['local_vertices'] and v['world_vertices']==old[n]['vertices'] and v['evaluated_matrix']==old[n]['evaluated_matrix'],'Frozen neutral extraction changed '+n
  e=metric([difference(apply(v['evaluated_matrix'],a),b) for a,b in zip(v['local_vertices'],v['world_vertices'])]);neutral_checks.append({'object':n,'matrix_vs_exported_world':e})
  if e['max_coordinate_m']>1e-4:errors.append({'stage':'neutral_extraction','object':n,'metric':e})
 write('neutral_extraction_errors.json',neutral_checks)
 assert not errors,'Neutral extraction gate failed'
 oldposes=json.loads((B38/'data/actual_pose_matrices_r3.json').read_text());assert len(oldposes)==117
 for idx,oldpose in enumerate(oldposes):
  ya,pa=oldpose['yaw'],oldpose['pitch']
  # Single chosen method: keep locations, scales, parent inverses and topology.
  yaw.rotation_euler=(0.,0.,math.radians(ya));pitch.rotation_euler=(math.radians(-pa),0.,0.)
  bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  posed={n:actual(n,dg) for n in owned};root_settings={o.name:channels(o) for o in roots}
  protection=[]
  for n in protected:
   o=bpy.data.objects[n]
   if [v for row in o.evaluated_get(dg).matrix_world for v in row]!=pre['objects'][n]['matrix']:protection.append(n)
  if protection:errors.append({'stage':'pose_protection','pose':idx,'objects':protection})
  for n,g in groups.items():
   q=posed[n];z=neutral[n];lv=z['local_vertices'];wv=z['world_vertices']
   if q['local_vertices']!=lv or q['triangles']!=z['triangles']:errors.append({'stage':'posed_local_geometry','pose':idx,'object':n});continue
   m0=z['evaluated_matrix'];mp=q['evaluated_matrix']
   # Independent ideal reference uses frozen neutral values and scalar trig only.
   ideal_world=[transform(v,ya,pa,g) for v in wv]
   ideal_matrix=[transform(apply(m0,v),ya,pa,g) for v in lv]
   current_matrix=[apply(mp,v) for v in lv]
   real_world=q['world_vertices']
   components={
    'matrix_vs_ideal_exported':metric([difference(a,b) for a,b in zip(current_matrix,ideal_world)]),
    'pose_matrix_chain':metric([difference(a,b) for a,b in zip(current_matrix,ideal_matrix)]),
    'neutral_world_chain':metric([difference(a,b) for a,b in zip(ideal_matrix,ideal_world)]),
    'actual_world_vs_ideal_exported':metric([difference(a,b) for a,b in zip(real_world,ideal_world)]),
    'posed_world_extraction':metric([difference(a,b) for a,b in zip(real_world,current_matrix)]),
    'old_B38_matrix_vs_ideal_exported':metric([difference(apply(oldpose['matrices'][n],v),b) for v,b in zip(lv,ideal_world)])}
   rec={'object':n,'group':g,'yaw':ya,'pitch':pa,'components':components,'object_evaluated_matrix_difference':max(abs(q['matrix'][i][j]-mp[i][j]) for i in range(4) for j in range(4))};records.append(rec)
   for key in ['matrix_vs_ideal_exported','actual_world_vs_ideal_exported']:
    if components[key]['max_coordinate_m']>1e-4:errors.append({'stage':key,'object':n,'yaw':ya,'pitch':pa,'metric':components[key]})
  for n,g in [('B14.laser.platform','fixed'),('B14.laser.yaw','yaw'),('B14.laser.pitch','pitch')]:
   origin=[neutral[n]['evaluated_matrix'][i][3] for i in range(3)];expected=transform(origin,ya,pa,g);e=metric([difference(posed[n]['world_origin'],expected)])
   r={'object':n,'yaw':ya,'pitch':pa,'origin_metric':e};root_records.append(r)
   if e['max_coordinate_m']>1e-4:errors.append({'stage':'root_origin','record':r})
  file='pose_%03d.json'%idx;write(file,{'index':idx,'yaw':ya,'pitch':pa,'objects':posed,'root_channels':root_settings,'protected_pose_matrix_differences':protection});pose_index.append({'index':idx,'yaw':ya,'pitch':pa,'path':str((RUN/'data'/file).relative_to(ROOT)),'sha256':sha(RUN/'data'/file)})
  # Preserve current-pose evidence, then stop on first failed pose; no later poses/methods.
  print('POSE',idx,ya,pa,'cumulative_gate_errors',len(errors),flush=True)
  if errors:break
 write('pose_index.json',pose_index);write('motion_comparison.json',{'threshold_coordinate_m':1e-4,'distance_reported_not_new_gate':True,'comparisons':records,'roots':root_records,'errors':errors})
 for key in records[0]['components']:
  worst=max(records,key=lambda r:r['components'][key]['max_coordinate_m']);summary[key]={'max_coordinate_m':worst['components'][key]['max_coordinate_m'],'object':worst['object'],'yaw':worst['yaw'],'pitch':worst['pitch'],'over_1e4':sum(r['components'][key]['max_coordinate_m']>1e-4 for r in records),'max_distance_m':max(r['components'][key]['max_distance_m'] for r in records)}
except Exception as e:
 errors.append({'stage':'exception','type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()});traceback.print_exc()
finally:
 # Restore the exact channels changed, not world-matrix inversions.
 for n,c in original_channels.items():bpy.data.objects[n].rotation_euler=c['rotation_euler']
 bpy.context.view_layer.update()
 restore_channels={n:channels(bpy.data.objects[n]) for n in original_channels};restored=restore_channels==original_channels
 post=snapshot() if pre is not None else None
 write('restoration.json',{'root_channels':restore_channels,'exact_channels_restored':restored,'snapshot_equal':post==pre if pre is not None else None,'changed_objects':[n for n in pre['objects'] if post['objects'].get(n)!=pre['objects'][n]] if pre else None,'candidate_sha256_after':sha(candidate),'candidate_same':sha(candidate)==D['protected_candidate']['sha256']})
 if not restored or (pre is not None and post!=pre):errors.append({'stage':'restoration','message':'Exact restore or full snapshot mismatch'})
 if sha(candidate)!=D['protected_candidate']['sha256']:errors.append({'stage':'candidate_sha','message':'Changed candidate file'})
 write('pose_result.json',{'method':'local_XYZ_Euler_yaw_Z_pitch_minus_X','completed_pose_count':len(pose_index),'not_run_pose_indices':list(range(len(pose_index),117)),'mesh_comparisons':len(records),'root_comparisons':len(root_records),'summary':summary,'errors':errors,'passed':not errors and len(pose_index)==117,'restored':restored,'model_saved':False,'script_seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'environment':{'blender':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'python':sys.version},'limits':'Pose-method validation only. No collision/interface/source/sweep/render or design acceptance.'})
 print('RESULT',json.dumps({'summary':summary,'errors':len(errors),'poses':len(pose_index),'restored':restored}),flush=True)
if errors or len(pose_index)!=117:raise RuntimeError('Read-only pose validation failed; no retry')
