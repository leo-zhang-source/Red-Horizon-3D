import sys,hashlib,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from snapshot import *
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
p=RUN/(args[0] if args else 'workfiles/exterior_candidate.blend');out=args[1] if len(args)>1 else 'check_r0.json'
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update();checks=[]
def ck(n,ok,d=None):checks.append({'name':n,'passed':bool(ok),'detail':d})
old=json.loads((RUN/'data/protected.json').read_text());bad=[]
for n,r in old.items():
 if n not in bpy.data.objects or object_record(bpy.data.objects[n])!=r:bad.append(n)
ck('1706 protected non-target objects exact',not bad,{'count':len(old),'bad':bad})
oldm=json.loads((RUN/'data/materials.json').read_text());bad=[n for n,r in oldm.items() if n not in bpy.data.materials or material_record(bpy.data.materials[n])!=r];ck('original materials unchanged',not bad,bad)
# Evaluated real scene spatial checks.
deps=bpy.context.evaluated_depsgraph_get();verts=[];faces=[];owners=[];tri=0;extverts=[]
for o in bpy.data.objects:
 if o.type!='MESH' or o.get('module') in ['reference','presentation']:continue
 e=o.evaluated_get(deps);m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles);v=[e.matrix_world@v.co for v in m.vertices];off=len(verts);verts.extend(v)
 if o.name.startswith('ext.'):extverts.extend(v)
 for f in m.polygons:faces.append([off+i for i in f.vertices]);owners.append(o.name)
 e.to_mesh_clear()
tree=BVHTree.FromPolygons(verts,faces)
def cast(a,b):
 a,b=Vector(a),Vector(b);delta=b-a
 if delta.length<.002:return None
 hit=tree.ray_cast(a,delta.normalized(),delta.length-.001)
 return owners[hit[2]] if hit[0] is not None else None
ck('hull dimensions 1800 x 2610',abs(bpy.data.objects['hull.upper'].dimensions.y-1800)<.001 and abs(bpy.data.objects['hull.upper'].dimensions.x-2610)<.001)
ck('new parts stay within planar silhouette bounds',all(-1307<v.x<1307 and -902<v.y<902 for v in extverts))
ck('scene budget',len(bpy.data.objects)<=3600 and tri<=400000,{'objects':len(bpy.data.objects),'triangles':tri})
ids=[o.get('asset_id',o.name) for o in bpy.data.objects];ck('stable unique IDs',len(ids)==len(set(ids)))
arch=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-05_2004_alien_decks_v03/data/architecture.json').read_text());bad=[]
for a,b in zip(arch['original_flight_route'],arch['original_flight_route'][1:]):
 for dx in [-5.5,0,5.5]:
  for dz in [-1,1]:
   hit=cast(Vector(a)+Vector((dx,0,dz)),Vector(b)+Vector((dx,0,dz)))
   if hit:bad.append(hit)
for x in [162.5,168,173.5,174.5,180,185.5,186.5,192,197.5]:
 for z in [-14,-4,3]:
  hit=cast((x,-901,z),(x,-612,z))
  if hit:bad.append(hit)
ck('flight route and three craft entrance envelope',not bad,bad)
bad=[];samples=0
for rec in arch['routes']:
 for a,b in zip(rec['points'],rec['points'][1:]):
  a,b=Vector(a),Vector(b);d=b-a
  for i in range(max(2,math.ceil(d.length))):
   p=a+d*i/max(1,math.ceil(d.length)-1);hit=cast(p+Vector((0,0,.4)),p+Vector((0,0,2.1)));samples+=1
   if hit and hit.startswith('ext.'):bad.append((rec['id'],hit))
ck('new exterior parts do not obstruct sampled interior headroom',not bad,{'samples':samples,'bad':bad[:30]})
def hulltree(side):
 vs=[];fs=[]
 for name in ['hull.'+side,'ext.repair_skin.'+side]:
  o=bpy.data.objects[name];k=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices);fs.extend([k+i for i in p.vertices] for p in o.data.polygons)
 return BVHTree.FromPolygons(vs,fs)
U=hulltree('upper');L=hulltree('lower');attach=json.loads((RUN/'data/attachments.json').read_text());bad=[]
for r in attach['attachments']:
 lower=r['side']=='lower';x,y=r['xy'];hit=(L if lower else U).ray_cast(Vector((x,y,-1000 if lower else 1000)),Vector((0,0,1 if lower else -1)))
 if hit[0] is None or abs(hit[0].z+r['offset']-r['base_z'])>.002:bad.append(r['id'])
 # Source plate bottom is directly inspected, not just build metadata.
 if r['id'].startswith('ext.plate.'):
  o=bpy.data.objects[r['id']];nearest=min((o.matrix_world@v.co for v in o.data.vertices),key=lambda p:(p.x-x)**2+(p.y-y)**2+abs(p.z-r['base_z'])**2)
  if (nearest-Vector((x,y,r['base_z']))).length>.003:bad.append(r['id']+' vertex')
ck('fitted plate vertices and shell attachments',not bad,{'samples':len(attach['attachments']),'bad':bad[:30]})
ck('armor replacement sufficient coverage',len(attach['panels'])>=90 and not any(o.name.startswith('armor.') for o in bpy.data.objects),{'panels':len(attach['panels'])})
ck('laser and turret detail follows original motion pivots',all(bpy.data.objects['ext.weapon.%d.sleeve.-1.0'%i].parent.name=='weapon.%d.recoil'%i for i in range(4)) and bpy.data.objects['ext.laser.focus_shoe.00'].parent.name=='laser.focus_pivot')
vs=[a.spaces.active for s in bpy.data.screens if s.name=='Layout' for a in s.areas if a.type=='VIEW_3D'];ck('saved exterior viewport clipping and hidden helpers',bool(vs) and all(v.clip_start>=1 and v.clip_end==15000 and not v.overlay.show_extras for v in vs))
ck('no missing external image dependencies',all(im.packed_file or im.source=='GENERATED' or not im.filepath or Path(bpy.path.abspath(im.filepath)).exists() for im in bpy.data.images))
meta=json.loads((RUN/'data/input_manifest.json').read_text());changed=[p for p,h in meta['runtime'].items() if not (ROOT/p).exists() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h];ck('runtime untouched during asset work',not changed,{'files':len(meta['runtime']),'changed':changed})
ck('source checkpoint hash unchanged',hashlib.sha256((ROOT/meta['source']).read_bytes()).hexdigest()==meta['sha256'])
r={'passed':all(c['passed'] for c in checks),'checks':checks};(RUN/'data'/out).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['passed']
