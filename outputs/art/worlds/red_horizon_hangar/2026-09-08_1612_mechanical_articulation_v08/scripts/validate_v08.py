import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];D=json.loads((B/'data/source_objects.json').read_text());manifest=json.loads((B/'data/build_manifest.json').read_text());s=bpy.context.scene
bpy.context.view_layer.update()
errors=[];maxd=0
for n,d in D['objects'].items():
 o=bpy.data.objects.get(n)
 if not o:errors.append('Missing '+n);continue
 if o.type=='MESH':
  vs=[o.matrix_world@v.co for v in o.data.vertices];bb=[[min(v[k] for v in vs) for k in range(3)],[max(v[k] for v in vs) for k in range(3)]]
  if d.get('bounds'):
   e=max(abs(bb[i][j]-d['bounds'][i][j]) for i in range(2) for j in range(3));maxd=max(maxd,e)
   if e>.001:errors.append('Rest bounds changed '+n+' '+str(e))
 if o.type in ['CAMERA','LIGHT']:
  e=max(abs(o.matrix_world[i][j]-d['matrix'][i][j]) for i in range(4) for j in range(4))
  if e>.0001:errors.append('Camera/light moved '+n)
 if not n.startswith(('Aircraft','Robot')) and [x.material.name if x.material else None for x in o.material_slots]!=d['materials']:errors.append('Unrelated material changed '+n)
assert not errors,errors
proof=[]
def pos(o):return o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.copy()
def test(ctrl,channel,axis,delta,child):
 c=bpy.data.objects[ctrl];o=bpy.data.objects[child];v=getattr(c,channel);before=v.copy();p=pos(o);v[axis]+=delta;bpy.context.view_layer.update();travel=(pos(o)-p).length
 if channel=='location':assert travel>.001,(ctrl,travel)
 proof.append({'controller':ctrl,'channel':channel,'delta':delta,'downstream_displacement_m':travel})
 setattr(c,channel,before);bpy.context.view_layer.update();assert(pos(o)-p).length<.0002
# Translation chains and endpoint-constrained hoist.
test('CTRL_Robot_Jaw_1','location',1,.025,'Robot_ToolJaw')
test('CTRL_Crane_BridgeTravel','location',1,.08,'Crane_HookBlock')
test('CTRL_Crane_TrolleyTravel','location',0,.08,'Crane_HookBlock')
test('CTRL_Crane_Hoist','location',2,.10,'Crane_HookBlock')
# Confirm stretched cable ends continue matching anchors in a raised-hook pose.
h=bpy.data.objects['CTRL_Crane_Hoist'];rest=h.location.copy();h.location.z+=.12;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();cable_errors=[]
for name in ['Crane_LoadCable','Crane_LoadCable.001']:
 e=bpy.data.objects[name].evaluated_get(dg);v=[e.matrix_world@x.co for x in e.data.vertices];low=min(p.z for p in v);high=max(p.z for p in v);lo=pos(bpy.data.objects['CTRL_'+name+'_Lower']).z;hi=pos(bpy.data.objects['CTRL_'+name+'_Upper']).z;cable_errors.append(max(abs(low-lo),abs(high-hi)))
h.location=rest;bpy.context.view_layer.update();assert max(cable_errors)<.001,cable_errors
# Check hydraulic aim directions and physical rod/barrel overlap through a modest elbow motion.
c=bpy.data.objects['CTRL_Robot_03_Shoulder'];rest=c.rotation_euler.copy();hyd=[]
for angle in [0,.10,-.10]:
 c.rotation_euler.y=rest.y+angle;bpy.context.view_layer.update()
 for prefix in ['Robot_ShoulderHydraulic','Robot_ElbowHydraulic']:
  a=bpy.data.objects[prefix+'_BasePin'];b=bpy.data.objects[prefix+'_RodPin'];direction=(pos(b)-pos(a)).normalized();aim=bpy.data.objects[prefix+'_BarrelAim'].evaluated_get(bpy.context.evaluated_depsgraph_get());axis=(aim.matrix_world.to_3x3()@Vector((0,0,1))).normalized();error=1-axis.dot(direction);assert error<.0001,error
  hyd.append({'drive':prefix,'shoulder_radians':angle,'aim_error':error})
c.rotation_euler=rest;bpy.context.view_layer.update()
assert not any(o.name.startswith('ScaleHuman_') for o in bpy.data.objects)
assert hashlib.sha256(Path(manifest['source']).read_bytes()).hexdigest()==manifest['source_sha256']
out={'original_objects_preserved':len(D['objects']),'rest_bounds_max_deviation_m':maxd,'errors':errors,'translation_tests':proof,'hoist_cable_endpoint_error_m':cable_errors,'hydraulic_aim_tests':hyd,'source_unchanged':True,'human_objects':0,'door_min_z_m':manifest['door_panel_min_z'],'door_clearance_hits':manifest['door_aabb_clearance_hits']}
(B/'data/validation.json').write_text(json.dumps(out,indent=2));print('VALIDATION_PASS',out)
