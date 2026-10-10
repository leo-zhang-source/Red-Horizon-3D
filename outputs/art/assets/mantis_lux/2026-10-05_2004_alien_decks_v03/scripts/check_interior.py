import sys,json,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();checks=[]
def ck(n,ok,d=None):checks.append({'name':n,'passed':bool(ok),'detail':d})
old=json.loads((RUN/'data/protected_scene.json').read_text());bad=[];maxerr=0
for name,r in old.items():
 o=bpy.data.objects.get(name)
 if not o:bad.append(name+' missing');continue
 if r['parent']!=(o.parent.name if o.parent else None):bad.append(name+' parent')
 maxerr=max(maxerr,max(abs(o.matrix_world[i][j]-r['matrix'][i][j]) for i in range(4) for j in range(4)))
 if o.type=='MESH':
  if [m.name for m in o.data.materials]!=r['materials'] or [list(p.vertices) for p in o.data.polygons]!=r['faces']:bad.append(name+' materials/topology')
  if len(o.data.vertices)!=len(r['vertices']):bad.append(name+' verts')
  else:
   for v,p in zip(o.data.vertices,r['vertices']):maxerr=max(maxerr,(v.co-Vector(p)).length)
ck('322 original exterior flight core mechanism objects protected',not bad and maxerr<.001,{'max_error':maxerr,'bad':bad})
verts=[];faces=[];owners=[];triangles=0
for o in bpy.data.objects:
 if o.type!='MESH' or o.get('module') in ['reference','presentation']:continue
 e=o.evaluated_get(deps);me=e.to_mesh();off=len(verts);verts.extend(e.matrix_world@v.co for v in me.vertices)
 me.calc_loop_triangles();triangles+=len(me.loop_triangles)
 for p in me.polygons:faces.append([off+i for i in p.vertices]);owners.append(o.name)
 e.to_mesh_clear()
bvh=BVHTree.FromPolygons(verts,faces)
def cast(a,b):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<.00001:return None
 p,n,idx,dist=bvh.ray_cast(a,d.normalized(),d.length-.002)
 return {'object':owners[idx],'at':list(p)} if p is not None else None
arch=json.loads((RUN/'data/architecture.json').read_text());floorbad=[];headbad=[];sweepbad=[];samples=0
for rec in arch['routes']:
 for a,b in zip(rec['points'],rec['points'][1:]):
  a,b=Vector(a),Vector(b);delta=b-a;hd=Vector((delta.x,delta.y,0));perp=Vector((-hd.y,hd.x,0)).normalized();n=max(1,math.ceil(hd.length/.35));slope=abs(delta.z)>.01
  for off in [-.4,0,.4]:
   for i in range(n+1):
    p=a+delta*i/n+perp*off;samples+=1
    hit=bvh.ray_cast(p+Vector((0,0,.45)),Vector((0,0,-1)),.9)
    boundary_step=hit[0] is not None and owners[hit[2]].endswith('.treads') and any((Vector((p.x,p.y,0))-Vector((st['a'][0],st['a'][1],0))).length<.5 for st in arch['stairs'])
    tolerance=.25 if slope else (.21 if boundary_step else .12)
    if hit[0] is None or abs(hit[0].z-p.z)>tolerance:
     if len(floorbad)<40:floorbad.append({'route':rec['id'],'at':list(p),'hit':owners[hit[2]] if hit[0] else None,'hit_z':hit[0].z if hit[0] else None})
     continue
    ground=hit[0];ceiling=cast(ground+Vector((0,0,.08)),ground+Vector((0,0,2.18)))
    if ceiling and len(headbad)<40:headbad.append({'route':rec['id'],**ceiling})
   for z in [.8,2.1]:
    hit=cast(a+perp*off+Vector((0,0,z)),b+perp*off+Vector((0,0,z)))
    if hit and len(sweepbad)<40:sweepbad.append({'route':rec['id'],**hit})
ck('sampled route floors continuous on flat and stairs',not floorbad,{'samples':samples,'failures':floorbad})
ck('2.1m headroom above actual sampled ground',not headbad,headbad)
ck('0.8m-wide body route sweeps clear',not sweepbad,sweepbad)
# Actual stair mesh: tread elevations and run measured from vertices, not metadata alone.
sbad=[]
for rec in arch['stairs']:
 o=bpy.data.objects[rec['id']+'.treads'];a,b=Vector(rec['a']),Vector(rec['b']);u=Vector((b.x-a.x,b.y-a.y,0)).normalized();v=Vector((-u.y,u.x,0));pts=[o.matrix_world@p.co for p in o.data.vertices];zs=sorted(set(round(p.z,4) for p in pts));ts=sorted(set(round((p-a).dot(u),4) for p in pts))
 # Extrusion adds two underside vertices; exclude those before checking the walking profile.
 profile=pts[1:len(pts)//2-1];walkzs=sorted(set(round(p.z,4) for p in profile));rises=[b-a for a,b in zip(walkzs,walkzs[1:])];treads=[b-a for a,b in zip(ts,ts[1:])]
 width=max(p.dot(v) for p in pts)-min(p.dot(v) for p in pts)
 if max(rises,default=0)>.201 or min(treads,default=0)<.399 or width<5.99:sbad.append(rec['id'])
ck('six actual stair flights: 0.2m risers / 0.4m treads / >=6m width',len(arch['stairs'])==6 and not sbad,sbad)
ck('three 16m-separated functional decks',arch['levels']=={'lower':-34,'main':-18,'upper':-2} and all(abs(bpy.data.objects[r['id']+'.floor'].location.z+1-r['floor_z'])<.01 for r in arch['rooms'] if r['id']!='r04'))
ck('nine rooms retain distinct missions',len(arch['rooms'])==9 and sum(r['kind']=='combat' for r in arch['rooms'])==5 and sum(r['kind']=='intel' for r in arch['rooms'])==2)
# Real source hull contacts, using saved sampled points and current source geometry.
o=bpy.data.objects['hull.lower'];tree=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons]);supportbad=[]
for s in arch['supports']:
 hit=tree.ray_cast(Vector((s['base'][0],s['base'][1],-36)),Vector((0,0,-1)),300)
 ob=bpy.data.objects[s['id']];world=[ob.matrix_world@v.co for v in ob.data.vertices];actual_low=min(v.z for v in world);actual_top=max(v.z for v in world)
 if hit[0] is None or abs(hit[0].z+1-s['base'][2])>.01 or abs(actual_low-s['base'][2])>.01 or abs(actual_top+42)>.01:supportbad.append(s['id'])
ck('keel supports terminate at measured inner hull',len(arch['supports'])>=16 and not supportbad,{'count':len(arch['supports']),'bad':supportbad})
flightbad=[]
for a,b in zip(arch['original_flight_route'],arch['original_flight_route'][1:]):
 for dx in [-5.5,0,5.5]:
  for dz in [-1,1]:
   hit=cast(Vector(a)+Vector((dx,0,dz)),Vector(b)+Vector((dx,0,dz)))
   if hit:flightbad.append(hit)
ck('original fly-in and landing route preserved',not flightbad,flightbad[:10])
inletbad=[]
for x in [162.5,168,173.5,174.5,180,185.5,186.5,192,197.5]:
 hit=cast((x,-901,-4),(x,-612,-4))
 if hit:inletbad.append(hit)
ck('40m inlet still permits three span envelopes',not inletbad,inletbad)
ck('lift independent parked platform and closed remote gates',bpy.data.objects['lift.platform'].parent.name=='lift.platform.pivot' and abs(bpy.data.objects['lift.platform.pivot'].location.z+18)<.001 and all('lift.gate.%d.%d'%(z,s) in bpy.data.objects for z in [-34,-2] for s in [-1,1]))
ck('airlock has four independently sliding leaves',sum(o.name.startswith('airlock.') and o.type=='EMPTY' for o in bpy.data.objects)==4)
ck('coolant supply return and laser power trunk modeled',all('systems.coolant.'+str(s)+'.00' in bpy.data.objects for s in [-1,1]) and 'systems.power_spine.00' in bpy.data.objects)
meta=json.loads((RUN/'data/input_manifest.json').read_text());changed=[]
for r in meta['sources']+meta['protected']:
 p=Path(r['path']);p=p if p.is_absolute() else ROOT/p
 if hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256']:changed.append(str(p))
ck('previous source and 555 runtime files unchanged',not changed,changed)
ck('IDs unique and asset budget respected',len(set(o.get('asset_id',o.name) for o in bpy.data.objects))==len(bpy.data.objects) and len(bpy.data.objects)<=2400 and triangles<=250000,{'objects':len(bpy.data.objects),'triangles':triangles})
ck('no external texture dependencies',all(i.packed_file or i.source in ['GENERATED','VIEWER'] for i in bpy.data.images))
suffix=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'r0';result={'passed':all(c['passed'] for c in checks),'checks':checks,'triangles':triangles};(RUN/('data/check_'+suffix+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed'],'Architecture checks failed'
