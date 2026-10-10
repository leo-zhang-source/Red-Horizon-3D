import bpy,bmesh,json,hashlib,ast
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parents[1];r=json.loads((B/'data/change_manifest.json').read_text());s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
def geometry(o):
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices];fs=[list(t.vertices) for t in me.loop_triangles];bm=bmesh.new();bm.from_mesh(me)
 q={'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'volume':abs(bm.calc_volume(signed=True)),'degenerate_faces':sum(f.calc_area()<1e-12 for f in bm.faces),'triangles':len(fs)};bm.free();ev.to_mesh_clear();return vs,BVHTree.FromPolygons(vs,fs,all_triangles=True),q
def bounds(obs):
 vs=[]
 for o in obs:
  if o.type=='MESH':vs.extend(geometry(o)[0])
 lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)];return {'min':lo,'max':hi,'dimensions':[b-a for a,b in zip(lo,hi)]}
out={'mesh_quality':{},'mirror_errors':{},'clearance_intrusions':[],'protected_violations':r['protected_violations'],'source_unchanged':hashlib.sha256(Path(r['source']).read_bytes()).hexdigest()==r['source_sha256']}
for n in r['modified']+r['created']:
 o=bpy.data.objects[n]
 if o.type=='MESH':out['mesh_quality'][n]=geometry(o)[2]
for n in ['Aircraft_Main','Aircraft_BellyKeel','Aircraft_NoseDorsalAccess','Aircraft_Tail_DorsalServiceSkin']:
 vs,bt,q=geometry(bpy.data.objects[n]);out['mirror_errors'][n]=max(bt.find_nearest(Vector((-v.x,v.y,v.z)))[3] for v in vs)
for kind in ['NoseShoulderChine','TailRootFairing']:
 vs,_,_=geometry(bpy.data.objects['Aircraft_Port_'+kind]);_,bt,_=geometry(bpy.data.objects['Aircraft_Starboard_'+kind]);out['mirror_errors'][kind]=max(bt.find_nearest(Vector((-v.x,v.y,v.z)))[3] for v in vs)
for o in s.objects:
 if o.type not in ('MESH','CURVE') or not o.name.startswith('Door_'):continue
 vs,_,_=geometry(o);lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)]
 if all(hi[i]>[-6.5,-32,0][i]+1e-5 and lo[i]<[6.5,-20,7][i]-1e-5 for i in range(3)):out['clearance_intrusions'].append(o.name)
out['aircraft_bounds']=bounds(bpy.data.collections['Aircraft'].all_objects)
# The same cavity ray is evaluated against the body alone: no new roof under the glass.
main=bpy.data.objects['Aircraft_Main'];hit,p,_,_=main.ray_cast(Vector((0,-1.8,4)),Vector((0,0,-1)));out['cockpit_floor_z']=p.z;assert hit and abs(p.z-2.18)<.01
# Compare the outer game-space envelope against the actual input file.
bpy.ops.wm.open_mainfile(filepath=r['source']);s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
out['source_aircraft_bounds']=bounds(bpy.data.collections['Aircraft'].all_objects)
out['envelope_delta']=[a-b for a,b in zip(out['aircraft_bounds']['dimensions'],out['source_aircraft_bounds']['dimensions'])]
out['envelope_preserved']=max(abs(x) for x in out['envelope_delta'])<.015
out['passed']=out['envelope_preserved'] and out['source_unchanged'] and not out['clearance_intrusions'] and not out['protected_violations'] and all(q['nonmanifold_edges']==0 and q['volume']>1e-8 and q['degenerate_faces']==0 for q in out['mesh_quality'].values()) and max(out['mirror_errors'].values())<.005
(B/'data/validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert out['passed']
