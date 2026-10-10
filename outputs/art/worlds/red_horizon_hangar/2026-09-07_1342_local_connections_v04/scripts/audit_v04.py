import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parents[1];s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();cache={}
def geo(o):
 if o.name in cache:return cache[o.name]
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices];ts=[tuple(t.vertices) for t in me.loop_triangles];ev.to_mesh_clear();bb=[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]];bv=BVHTree.FromPolygons(vs,ts,all_triangles=True);cache[o.name]=(vs,bb,bv);return cache[o.name]
def overlap(a,b):return len(geo(bpy.data.objects[a])[2].overlap(geo(bpy.data.objects[b])[2]))
r={'pairs':{},'clearance':[],'loose_candidates':[],'cabinet_neighbours':[]}
for label,suf in [('Port',''),('Starboard','.001')]:
 for a,b in [('Aircraft_IntakeSurround'+suf,'Aircraft_'+label+'_SweptWing'),('Aircraft_IntakeSurround'+suf,'Aircraft_'+label+'_WingRootFairing'),('Aircraft_WingServicePanel'+suf,'Aircraft_EngineArmor'+suf),('Aircraft_WingLeadingWear'+suf,'Aircraft_EngineArmor'+suf)]:r['pairs'][a+' / '+b]=overlap(a,b)
for o in s.objects:
 if o.name.startswith('Door_') and o.type in ('MESH','CURVE'):
  _,b,_=geo(o)
  if all(b[1][i]>[-6.5,-32,0][i]+1e-5 and b[0][i]<[6.5,-20,7][i]-1e-5 for i in range(3)):r['clearance'].append(o.name)
# Find detached aircraft mesh components via closest-vertex surface distance.
air=[o for o in bpy.data.collections['Aircraft'].objects if o.type=='MESH'];others=[o for o in s.objects if o.type=='MESH' and (o.name.startswith(('Maintenance','Damage_Tilted','Floor_')))]
for a in air:
 av,ab,at=geo(a)
 if ab[0][2]<.006:continue
 near=[]
 for b in air+others:
  if a==b:continue
  bv,bb,bt=geo(b)
  gap=sum(max(0,bb[0][i]-ab[1][i],ab[0][i]-bb[1][i])**2 for i in range(3))**.5
  if gap>.16:continue
  dist=min(bt.find_nearest(v)[3] for v in av)
  if dist<.016 or at.overlap(bt):near.append((b.name,dist))
 if not near:r['loose_candidates'].append(a.name)
for n in ['West_ServiceManifold','West_ServiceManifold.001','West_ServiceManifold.002']:
 a=bpy.data.objects[n];_,ab,at=geo(a)
 for b in s.objects:
  if b.type!='MESH' or b==a or b.name.startswith('ServiceCabinet_'):continue
  _,bb,bt=geo(b)
  if all(ab[1][i]>bb[0][i]+.003 and bb[1][i]>ab[0][i]+.003 for i in range(3)):
   if at.overlap(bt):r['cabinet_neighbours'].append([n,b.name])
(B/'data/geometry_audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
import bmesh
r['frame_quality']={};r['chock_contact']={};r['mirror_max_surface_error']={}
for n in ['Aircraft_IntakeSurround','Aircraft_IntakeSurround.001']:
 ev=bpy.data.objects[n].evaluated_get(dg);me=ev.to_mesh();bm=bmesh.new();bm.from_mesh(me)
 r['frame_quality'][n]={'volume_m3':abs(bm.calc_volume(signed=True)),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)};bm.free();ev.to_mesh_clear()
for label,idx in [('Nose',0),('Port',2),('Starboard',4)]:
 tyres=[o for o in s.objects if o.name.startswith('Aircraft_'+label+'_Tyre')]
 for j in [idx,idx+1]:
  n='Aircraft_WheelChock'+('' if j==0 else f'.{j:03d}');o=bpy.data.objects[n];av,ab,at=geo(o);dist=100;hits=0
  for t in tyres:
   bv,bb,bt=geo(t);dist=min(dist,min(at.find_nearest(v)[3] for v in bv),min(bt.find_nearest(v)[3] for v in av));hits+=len(at.overlap(bt))
  r['chock_contact'][n]={'lowest_z':ab[0][2],'tire_gap_m':dist,'surface_intersections':hits}
for a,b in [('Aircraft_IntakeSurround','Aircraft_IntakeSurround.001'),('Aircraft_Port_WingRootFairing','Aircraft_Starboard_WingRootFairing'),('Aircraft_Port_PodSaddle_0','Aircraft_Starboard_PodSaddle_0'),('Aircraft_Port_PodSaddle_1','Aircraft_Starboard_PodSaddle_1')]:
 av,_,_=geo(bpy.data.objects[a]);_,_,bt=geo(bpy.data.objects[b]);r['mirror_max_surface_error'][a]=max(bt.find_nearest(Vector((-v.x,v.y,v.z)))[3] for v in av)
r['passed']=not any(r['pairs'].values()) and not r['clearance'] and not r['loose_candidates'] and not r['cabinet_neighbours'] and all(q['volume_m3']>.18 and q['nonmanifold_edges']==0 for q in r['frame_quality'].values()) and all(q['tire_gap_m']<.008 and q['surface_intersections']==0 and abs(q['lowest_z'])<.0001 for q in r['chock_contact'].values()) and all(v<.02 for v in r['mirror_max_surface_error'].values())
(B/'data/geometry_audit.json').write_text(json.dumps(r,indent=2));print('FINAL_VALIDATION',json.dumps(r),flush=True)
assert r['passed']
r['aircraft_meshes_screened']=len(air);r['intake_lower_nearby_intersections']=[]
for g in [o for o in s.objects if o.type=='MESH' and ('Intake' in o.name or 'VaneAnchorRail' in o.name)]:
 _,gb,gt=geo(g)
 for o in s.objects:
  if o.type!='MESH' or not any(t in o.name.lower() for t in ['ramp','grate','tyre','bellykeel']):continue
  _,ob,ot=geo(o)
  if all(gb[1][i]>ob[0][i] and ob[1][i]>gb[0][i] for i in range(3)) and gt.overlap(ot):r['intake_lower_nearby_intersections'].append([g.name,o.name])
assert not r['intake_lower_nearby_intersections']
(B/'data/geometry_audit.json').write_text(json.dumps(r,indent=2));print('LOWER_CLEARANCE_PASS',flush=True)
