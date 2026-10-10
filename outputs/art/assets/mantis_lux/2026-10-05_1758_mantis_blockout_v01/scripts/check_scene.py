"""Independent checks against evaluated meshes, not build parameters."""
import bpy,json,math,time,hashlib,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent.parent
start=time.monotonic();deps=bpy.context.evaluated_depsgraph_get();checks=[]
def check(name,passed,detail=None):checks.append({'name':name,'passed':bool(passed),'detail':detail})
asset=[o for o in bpy.data.objects if o.type=='MESH' and o.get('module') not in ['presentation','reference','construction']]
verts=[];faces=[];owners=[];total=0
for o in asset:
 ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();total+=len(me.loop_triangles)
 offset=len(verts);verts.extend([ev.matrix_world@v.co for v in me.vertices])
 for p in me.polygons:faces.append(tuple(offset+i for i in p.vertices));owners.append(o.name)
 ev.to_mesh_clear()
bvh=BVHTree.FromPolygons(verts,faces)
def bounds(o):
 ev=o.evaluated_get(deps);m=ev.to_mesh();v=[ev.matrix_world@p.co for p in m.vertices];ev.to_mesh_clear();return [min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]
lo,hi=bounds(bpy.data.objects['hull.upper']);length=hi[1]-lo[1]
pl,ph=bounds(bpy.data.objects['reference.player']);player=ph[1]-pl[1]
check('hull_length_1200m',abs(length-1200)<.1,length)
check('player_length_12m',abs(player-12)<.01,player)
check('length_ratio_100',abs(length/player-100)<.02,length/player)
check('triangle_budget',total<=150000,total);check('object_budget',len(asset)<=700,len(asset))
ids=[o.get('asset_id') for o in bpy.data.objects if o.get('module') not in [None,'presentation']]
check('unique_stable_ids',len(ids)==len(set(ids)),len(ids))
for i in range(4):
 check('weapon_%d_hierarchy'%i,bpy.data.objects['weapon.%d.pitch'%i].parent.name=='weapon.%d.yaw'%i and bpy.data.objects['weapon.%d.recoil'%i].parent.name=='weapon.%d.pitch'%i)
for s in [-1,1]:
 leaf=bpy.data.objects['door.flight.leaf.'+str(s)];l,h=bounds(leaf)
 check('door_leaf_outside_opening_'+str(s),h[0]<=230 if s==-1 else l[0]>=370,[l,h])
# Entire fly-in mouth envelope; points are not allowed to pass through any collision-worthy surface.
flight_fail=[]
for x in [231,240,270,300,330,360,369]:
 for z in [-10,0,15,40,60,67]:
  a=Vector((x,-500,z));d=Vector((0,1,0));hit,normal,index,distance=bvh.ray_cast(a,d,214)
  if hit is not None:flight_fail.append({'x':x,'z':z,'object':owners[index],'point':list(hit)})
check('entry_clear_140x80_sampled',not flight_fail,flight_fail)
layout=json.loads((R/'data/layout.json').read_text())
route_fail=[]
for kind,radius in [('flight_route',5.5),('walk_route',.35)]:
 points=layout[kind]
 for j,(a,b) in enumerate(zip(points,points[1:])):
  a,b=Vector(a),Vector(b)
  for dx in [-radius,0,radius]:
   aa=a+Vector((dx,0,0));bb=b+Vector((dx,0,0));delta=bb-aa
   hit,normal,index,distance=bvh.ray_cast(aa,delta.normalized(),delta.length)
   if hit is not None:route_fail.append({'route':kind,'segment':j,'offset':dx,'object':owners[index],'point':list(hit)})
check('continuous_flight_and_walk_paths',not route_fail,route_fail)
# Interior cavity sampled vertically across its usable floor footprint.
cavity_fail=[]
for x in [156,200,270,330,384]:
 for y in [-278,-220,-165,-90,-50]:
  hit,n,idx,d=bvh.ray_cast(Vector((x,y,-10)),Vector((0,0,1)),77)
  if hit is not None:cavity_fail.append({'x':x,'y':y,'object':owners[idx],'point':list(hit)})
check('arena_80m_clear_height_sampled',not cavity_fail,cavity_fail)
# Human route headroom and continuous physical floor, ignoring thin guide stripes.
floor_fail=[];head_fail=[]
for x in range(48,261,2):
 hit,n,idx,d=bvh.ray_cast(Vector((x,-10,-10.1)),Vector((0,0,-1)),3)
 if hit is None or abs(hit.z+12)>.1:floor_fail.append({'x':x,'hit':list(hit) if hit else None,'object':owners[idx] if hit else None})
 hit,n,idx,d=bvh.ray_cast(Vector((x,-10,-10.05)),Vector((0,0,1)),2.05)
 if hit is not None:head_fail.append({'x':x,'object':owners[idx]})
check('walk_floor_continuity',not floor_fail,floor_fail);check('human_headroom_4m',not head_fail,head_fail)
# Source/engine regression: every original protected resource remains unchanged.
manifest=json.loads((R/'data/input_manifest.json').read_text());changed=[]
for rec in manifest['protected']:
 p=Path(rec['path'])
 if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=rec['sha256']:changed.append(rec['path'])
check('protected_originals_unchanged',not changed,{'count':len(manifest['protected']),'changed':changed})
missing=[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()]
check('external_dependencies_present',not missing,missing)
check('scene_reopened',Path(bpy.data.filepath).suffix=='.blend',bpy.data.filepath)
result={'passed':all(c['passed'] for c in checks),'checks':checks,'triangles':total,'asset_meshes':len(asset),'seconds':time.monotonic()-start,'limits':'Geometric samples only; no Godot physics, frame-rate or human playtest claim.'}
out=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'scene_check_r0.json'
(R/'data'/out).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
assert result['passed'],'Structural checks failed; see saved evidence'
