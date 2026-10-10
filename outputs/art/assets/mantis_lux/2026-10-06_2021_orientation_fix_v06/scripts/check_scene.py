import sys,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import *
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['workfiles/candidate.blend','check_r0.json'];bpy.ops.wm.open_mainfile(filepath=str(RUN/args[0]));bpy.context.view_layer.update();checks=[]
def ck(n,p,d=None):checks.append({'name':n,'passed':bool(p),'detail':d})
src=json.loads((RUN/'data/source_snapshot.json').read_text());removed=json.loads((RUN/'data/removal_targets.json').read_text());bad=[]
for n,r in src['objects'].items():
 if n in removed:continue
 o=bpy.data.objects.get(n)
 if o is None:bad.append(n);continue
 a=object_record(o);a['visibility']=[o.hide_render,o.hide_viewport]
 if a!=r:bad.append(n)
ck('non-target exact geometry transforms parents materials properties visibility',not bad,{'count':len(src['objects'])-len(removed),'bad':bad})
ck('all 70 pointed bow gun parts removed',all(n not in bpy.data.objects for n in removed) and len(removed)==70)
ck('central laser and broad stern gun pivots restored',all(n in bpy.data.objects for n in ['laser.mount','laser.focus_pivot','weapon.0.mount','weapon.1.mount']))
ck('source materials unchanged',all(n in bpy.data.materials and material_record(bpy.data.materials[n])==r for n,r in src['materials'].items()))
ck('world and original lights unchanged',material_record(bpy.context.scene.world)==src['world'] and all({'type':bpy.data.objects[n].data.type,'energy':bpy.data.objects[n].data.energy,'color':list(bpy.data.objects[n].data.color)}==r for n,r in src['lights'].items()))
ck('hull 1800m length 2610m width',abs(bpy.data.objects['hull.upper'].dimensions.y-1800)<.002 and abs(bpy.data.objects['hull.upper'].dimensions.x-2610)<.002)
new=[o for o in bpy.data.objects if o.name.startswith('next.')];points=[];tri=0;bad=[];deps=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
 if o.type!='MESH':continue
 ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();tri+=len(me.loop_triangles)
 if o in new:
  points.extend(ev.matrix_world@v.co for v in me.vertices)
  bm=bmesh.new();bm.from_mesh(me)
  if any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1e-7 for f in bm.faces):bad.append(o.name)
  bm.free()
 ev.to_mesh_clear()
ck('new solid meshes manifold with nondegenerate faces',not bad,bad)
ck('new parts confined to aft belly envelope',all(320<abs(p.x)<400 and -775<=p.y<=-510 and -250<p.z<30 for p in points),{'min':[min(p[i] for p in points) for i in range(3)],'max':[max(p[i] for p in points) for i in range(3)]})
ck('budget',len(bpy.data.objects)<=3600 and tri<=400000,{'objects':len(bpy.data.objects),'triangles':tri})
ids=[o.get('asset_id',o.name) for o in bpy.data.objects];ck('unique stable IDs',len(ids)==len(set(ids)))
h=bpy.data.objects['hull.lower'];tree=BVHTree.FromPolygons([h.matrix_world@v.co for v in h.data.vertices],[list(p.vertices) for p in h.data.polygons]);bad=[]
for r in json.loads((RUN/'data/contacts.json').read_text()):
 p=Vector(r['point']);hit=tree.ray_cast(Vector((p.x,p.y,-1000)),Vector((0,0,1)));o=bpy.data.objects[r['object']]
 if hit[0] is None or (hit[0]-p).length>.02 or min((o.matrix_world@v.co-p).length for v in o.data.vertices)>.02:bad.append(r)
ck('16 saddle corners touch actual hull',not bad,{'samples':16,'bad':bad})
ck('24 independent nozzle petal pivots',all(bpy.data.objects['next.drive.%d.petal.%02d.blade'%(s,j)].parent.name=='next.drive.%d.petal.%02d.pivot'%(s,j) for s in [-1,1] for j in range(12)))
# Every added mesh is below lower shell where its footprint hits hull. Saddles legitimately end at shell.
bad=[]
for o in new:
 if o.type!='MESH':continue
 for v in o.data.vertices:
  p=o.matrix_world@v.co;hit=tree.ray_cast(Vector((p.x,p.y,-1000)),Vector((0,0,1)))
  if hit[0] is not None and p.z>hit[0].z+.02:bad.append(o.name);break
ck('added geometry stays outside lower hull',not bad,bad)
# Explicit protected flight and entrance: new components are spatially disjoint from route volume.
arch=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-05_2004_alien_decks_v03/data/architecture.json').read_text());vs=[];fs=[]
for o in new:
 if o.type=='MESH':
  k=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices);fs.extend([k+i for i in f.vertices] for f in o.data.polygons)
nt=BVHTree.FromPolygons(vs,fs);bad=[]
for a,b in zip(arch['original_flight_route'],arch['original_flight_route'][1:]):
 for dx in [-5.5,0,5.5]:
  a1,b1=Vector(a)+Vector((dx,0,0)),Vector(b)+Vector((dx,0,0));delta=b1-a1
  if nt.ray_cast(a1,delta.normalized(),delta.length)[0] is not None:bad.append([a,b])
ck('flight route has no added obstruction',not bad)
# Independent orientation: pointed bow is +Y; exhaust axis of actual module must point -Y.
axes={};bad=[]
for side in [-1,1]:
 root=bpy.data.objects['next.drive.%d.mount'%side];axis=(root.matrix_world.to_3x3()@Vector((0,1,0))).normalized();axes[str(side)]=list(axis)
 if axis.y>-.999 or root.matrix_world.translation.y>=-500:bad.append(side)
ck('actual nozzle axes face broad stern minus Y',not bad,axes)
# Outward exhaust ray bundle includes entire 58m opening and extends beyond ship.
vsall=[];fsall=[]
for o in bpy.data.objects:
 if o.type!='MESH' or o.get('module') in ['reference','presentation']:continue
 ev=o.evaluated_get(deps);me=ev.to_mesh();k=len(vsall);vsall.extend(ev.matrix_world@v.co for v in me.vertices);fsall.extend([k+i for i in f.vertices] for f in me.polygons);ev.to_mesh_clear()
alltree=BVHTree.FromPolygons(vsall,fsall);hits=[]
for side in [-1,1]:
 root=bpy.data.objects['next.drive.%d.mount'%side]
 for dx in [-25,-12,0,12,25]:
  for dz in [-20,0,20]:
   if dx*dx+dz*dz>29*29:continue
   p=root.matrix_world@Vector((dx,250,dz))
   if alltree.ray_cast(p,Vector((0,-1,0)),500)[0] is not None:hits.append([side,dx,dz])
ck('exhaust exit bundle clear for 500m',not hits,hits)
ck('no missing external dependencies',all(i.packed_file or not i.filepath or Path(bpy.path.abspath(i.filepath)).exists() for i in bpy.data.images))
meta=json.loads((RUN/'data/input.json').read_text());ck('readonly source hash',hashlib.sha256((ROOT/meta['path']).read_bytes()).hexdigest()==meta['sha256'])
runtime=json.loads((RUN/'data/runtime_hashes.json').read_text());bad=[n for n,h in runtime.items() if not (ROOT/n).exists() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h];ck('game runtime unchanged',not bad,{'files':len(runtime),'bad':bad})
r={'passed':all(c['passed'] for c in checks),'checks':checks};(RUN/'data'/args[1]).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['passed']
