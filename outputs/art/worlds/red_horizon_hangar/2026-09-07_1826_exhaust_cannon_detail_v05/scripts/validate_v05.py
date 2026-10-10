import bpy,bmesh,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parents[1];r=json.loads((B/'data/change_manifest.json').read_text());s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();geometry={}
def geo(o):
 if o.name in geometry:return geometry[o.name]
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices];fs=[list(t.vertices) for t in me.loop_triangles];bm=bmesh.new();bm.from_mesh(me);quality={'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'volume':abs(bm.calc_volume(signed=True))};bm.free();ev.to_mesh_clear();tree=BVHTree.FromPolygons(vs,fs,all_triangles=True);geometry[o.name]=(vs,tree,quality);return geometry[o.name]
out={'mesh_quality':{},'depth_rays':{},'mirror_errors':{},'clearance_intrusions':[],'source_unchanged':hashlib.sha256(Path(r['source']).read_bytes()).hexdigest()==r['source_sha256']}
for n in r['modified']+r['created']:
 o=bpy.data.objects[n]
 if o.type=='MESH':out['mesh_quality'][n]=geo(o)[2]
for sign,label in [(-1,'Port'),(1,'Starboard')]:
 for title,origin,direction in [('Exhaust_Centre',(sign*2.15,5.35,2.03),(0,-1,0)),('Exhaust_Depth',(sign*2.15+.27,5.35,2.14),(0,-1,0)),('Cannon_Bore',(sign*1.43,-4.2,1.62),(0,1,0))]:
  hit,p,n,i,o,m=s.ray_cast(dg,Vector(origin),Vector(direction));assert hit
  out['depth_rays'][label+'_'+title]={'first_hit':o.name,'world_y':p.y,'distance':(p-Vector(origin)).length}
for n in r['created']:
 if n.startswith('Aircraft_Port_'):
  counterpart=n.replace('Aircraft_Port_','Aircraft_Starboard_')
  if counterpart not in bpy.data.objects:continue
  a,b=bpy.data.objects[n],bpy.data.objects[counterpart]
  if a.type=='MESH':vs,_,_=geo(a);_,bt,_=geo(b);out['mirror_errors'][n]=max(bt.find_nearest(Vector((-v.x,v.y,v.z)))[3] for v in vs)
for o in s.objects:
 if o.type not in ('MESH','CURVE') or not o.name.startswith('Door_'):continue
 vs,_,_=geo(o);lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)]
 if all(hi[i]>[-6.5,-32,0][i]+1e-5 and lo[i]<[6.5,-20,7][i]-1e-5 for i in range(3)):out['clearance_intrusions'].append(o.name)
out['depth_verified']=all(('ExhaustInner' in v['first_hit'] and 4.75<v['world_y']<4.79) if 'Centre' in n else (('ExhaustRecess' in v['first_hit'] and 4.29<v['world_y']<4.32) if 'Depth' in n else ('Cannon_BoreBack' in v['first_hit'] and -3.71<v['world_y']<-3.68)) for n,v in out['depth_rays'].items())
out['passed']=out['depth_verified'] and out['source_unchanged'] and not out['clearance_intrusions'] and all(v['nonmanifold_edges']==0 and v['volume']>1e-10 for v in out['mesh_quality'].values()) and max(out['mirror_errors'].values())<.006
(B/'data/validation.json').write_text(json.dumps(out,indent=2));print('PASSED',out['passed']);print(out['depth_rays']);print('mesh failures',[n for n,q in out['mesh_quality'].items() if q['nonmanifold_edges']]);print('max mirror error',max(out['mirror_errors'].values()));assert out['passed']
