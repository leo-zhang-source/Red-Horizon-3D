import sys,json,hashlib,math,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();checks=[]
def check(name,ok,detail=None):checks.append({'name':name,'passed':bool(ok),'detail':detail})
def bounds(o):
 pts=[o.matrix_world@Vector(v) for v in o.bound_box];return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
hlo,hhi=bounds(bpy.data.objects['hull.upper']);plo,phi=bounds(bpy.data.objects['reference.player'])
check('ship 1800m / player 12m = 150',abs(hhi[1]-hlo[1]-1800)<.1 and abs(phi[1]-plo[1]-12)<.001)
check('player wingspan 11m',abs(phi[0]-plo[0]-11)<.001)
check('entry deck and tunnel width 40m = 3.64 wingspans',abs(bpy.data.objects['entry.floor'].dimensions.x-40)<.001 and 3<40/11<4)
# Build actual evaluated scene triangle BVH; decorative reference craft/text are excluded.
verts=[];faces=[];face_names=[];tris=0
for ob in bpy.data.objects:
 if ob.type!='MESH' or ob.get('module') in ['reference','presentation']:continue
 ev=ob.evaluated_get(dg);me=ev.to_mesh();off=len(verts);verts.extend(ev.matrix_world@v.co for v in me.vertices)
 me.calc_loop_triangles();tris+=len(me.loop_triangles)
 for p in me.polygons:faces.append([off+i for i in p.vertices]);face_names.append(ob.name)
 ev.to_mesh_clear()
bvh=BVHTree.FromPolygons(verts,faces)
def blocked(a,b):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<.0001:return None
 hit=bvh.ray_cast(a,d.normalized(),d.length-.001)
 return {'object':face_names[hit[2]],'at':list(hit[0])} if hit[0] is not None else None
plan=json.loads((RUN/'data/map_plan.json').read_text());flight_bad=[]
# Three span envelopes through complete narrow front ingress, including the hull interface.
for cx in [168,180,192]:
 for dx in [-5.5,0,5.5]:
  for z in [-10,-4,0]:
   hit=blocked((cx+dx,-901,z),(cx+dx,-612,z))
   if hit:flight_bad.append(hit)
check('three aircraft parallel ingress clearance',not flight_bad,flight_bad[:15])
flight_bad=[]
for a,b in zip(plan['flight_route'],plan['flight_route'][1:]):
 for dx in [-5.5,0,5.5]:
  for dz in [-1,1]:
   hit=blocked(Vector(a)+Vector((dx,0,dz)),Vector(b)+Vector((dx,0,dz)))
   if hit:flight_bad.append(hit)
check('flight path to landing clear',not flight_bad,flight_bad[:12])
check('landing shoulder gaps closed',all(blocked((x,-345,10),(x,-310,10)) is not None for x in [55,305]))
check('old wing portal removed',not any(o.name.startswith('flight.portal') for o in bpy.data.objects))
rooms=plan['rooms'];check('9 rooms / 5 combat / 2 intel',len(rooms)==9 and sum(r['kind']=='combat' for r in rooms)==5 and sum(r['kind']=='intel' for r in rooms)==2)
check('actual room floor area 54700 square metres',abs(sum(bpy.data.objects[r['id']+'.floor'].dimensions.x*bpy.data.objects[r['id']+'.floor'].dimensions.y for r in rooms)-54700)<.1)
nodes={'landing','core'}|{r['id'] for r in rooms};seen={'landing'}
while True:
 new=seen|{e['to'] for e in plan['links'] if e['from'] in seen}|{e['from'] for e in plan['links'] if e['to'] in seen}
 if new==seen:break
 seen=new
check('all zones and core reachable with two graph loops',seen==nodes and len(plan['links'])-len(nodes)+1==2)
segments=[]
for e in plan['links']:segments.extend(zip(e['points'],e['points'][1:]))
for r in rooms:
 cx,cy=r['center'];w,l=r['size']
 for side,vals in r['doors'].items():
  for v in vals:
   edge={'E':(cx+w/2+2,v),'W':(cx-w/2-2,v),'N':(v,cy+l/2+2),'S':(v,cy-l/2-2)}[side];segments.append(((cx,cy),edge))
walk_bad=[];ground_bad=[]
for a,b in segments:
 d=Vector((b[0]-a[0],b[1]-a[1],0));perp=Vector((-d.y,d.x,0)).normalized()
 for off in [-.4,0,.4]:
  for z in [-17.7,-16.2]:
   aa=Vector((*a,z))+perp*off;bb=Vector((*b,z))+perp*off;hit=blocked(aa,bb)
   if hit:walk_bad.append(hit)
 for j in range(int(d.length)+1):
  p=Vector((*a,-17.8))+d*(j/max(1,int(d.length)))
  hit=bvh.ray_cast(p,Vector((0,0,-1)),.3)
  if hit[0] is None:ground_bad.append(list(p))
check('all links and room door routes pass 1.8m body clearance',not walk_bad,walk_bad[:20])
check('continuous walkable floor along all links',not ground_bad,ground_bad[:12])
check('large laser 130m muzzle and forward socket',abs(bpy.data.objects['laser.muzzle_armor'].dimensions.x-130)<.01 and bpy.data.objects['laser.muzzle_socket'].matrix_world.translation.y<-870)
laser_bad=[]
for x in [-30,0,30]:
 for z in [0,30,60]:
  hit=blocked((x,-878,z),(x,-1100,z))
  if hit:laser_bad.append(hit)
check('laser emission disk has unobstructed front clearance',not laser_bad,laser_bad)
check('focus geometry attached to animation pivot',all(bpy.data.objects[n].parent.name=='laser.focus_pivot' for n in ['laser.outer_focus','laser.inner_focus']))
check('laser recoil shrouds and focus pivot independent',all(n in bpy.data.objects for n in ['laser.recoil','laser.focus_pivot','laser.shroud.hinge.-1','laser.shroud.hinge.1']))
snapshot=json.loads((RUN/'data/source_scene_snapshot.json').read_text());mismatch=[];maxerr=0
for name,old in snapshot.items():
 o=bpy.data.objects.get(name)
 if not o:mismatch.append(name+' missing');continue
 if (o.parent.name if o.parent else None)!=old['parent']:mismatch.append(name+' parent')
 if o.type=='MESH':
  if [m.name for m in o.data.materials]!=old['materials']:mismatch.append(name+' materials')
  if len(o.data.vertices)!=len(old['vertices']):mismatch.append(name+' topology');continue
  for v,orig in zip(o.data.vertices,old['vertices']):maxerr=max(maxerr,(o.matrix_world@v.co-Vector(orig)*1.5).length)
check('protected geometry materials parents preserved at 1.5 scale',not mismatch and maxerr<=.02,{'max_vertex_error_m':maxerr,'mismatches':mismatch})
manifest=json.loads((RUN/'data/input_manifest.json').read_text());changed=[]
for row in manifest['sources']+manifest['protected']:
 p=Path(row['path']);p=p if p.is_absolute() else ROOT/p
 if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:changed.append(str(p))
check('source and both game projects unchanged',not changed,{'count':len(manifest['protected']),'changed':changed})
check('object and evaluated triangle budgets',len(bpy.data.objects)<1200 and tris<200000,{'objects':len(bpy.data.objects),'triangles':tris})
check('stable unique object IDs',len([o.get('asset_id',o.name) for o in bpy.data.objects])==len(set(o.get('asset_id',o.name) for o in bpy.data.objects)))
check('no external texture dependencies',all(im.packed_file or im.source in ['GENERATED','VIEWER'] for im in bpy.data.images))
result={'passed':all(c['passed'] for c in checks),'checks':checks,'triangles':tris};suffix=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'r0';(RUN/('data/check_'+suffix+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed'],'Scene checks failed'
