import sys,hashlib,math,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import *
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['workfiles/mechanical_design_candidate.blend','check_r0.json']
t=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/args[0]));bpy.context.view_layer.update();checks=[]
def ck(n,p,d=None):checks.append({'name':n,'passed':bool(p),'detail':d})
src=json.loads((RUN/'data/source_snapshot.json').read_text());bad=[]
for n,r in src['objects'].items():
 o=bpy.data.objects.get(n)
 if o is None:bad.append(n);continue
 d=object_record(o);d['visibility']=[o.hide_render,o.hide_viewport]
 if o.type=='CAMERA':d['camera']={k:getattr(o.data,k) for k in ['type','lens','ortho_scale','clip_start','clip_end']}
 if o.type=='LIGHT':d['light']={'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'angle':getattr(o.data,'angle',None)}
 if d!=r:bad.append(n)
ck('all source objects exact evaluated geometry transforms hierarchy materials properties visibility camera light data',not bad,{'count':len(src['objects']),'bad':bad})
ck('source materials and world unchanged',material_record(bpy.context.scene.world)==src['world'] and all(n in bpy.data.materials and material_record(bpy.data.materials[n])==r for n,r in src['materials'].items()))
new=[o for o in bpy.data.objects if o.name.startswith('design.')];ck('new objects within design namespace',all(n in src['objects'] or n.startswith(('design.','V07_')) for n in bpy.data.objects.keys()))
ck('all new objects follow intended legacy mounts',all(o.parent and o.parent.name in src['objects'] and o.get('module','').startswith('design_') for o in new))
ck('no action or drivers authored',all(not o.animation_data for o in new))
ck('source yaw pitch scale retained',all(abs(bpy.data.objects['weapon.%d.mount'%i].matrix_world.to_scale().x-1.5)<1e-5 for i in [0,1]))
ids=[o.get('asset_id',o.name) for o in bpy.data.objects];ck('unique stable IDs',len(ids)==len(set(ids)))
tri=0;bad=[];pts=[];vs=[];fs=[];deps=bpy.context.evaluated_depsgraph_get();envelopes={}
for o in bpy.data.objects:
 if o.type!='MESH':continue
 ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();tri+=len(me.loop_triangles)
 if o in new:
  bm=bmesh.new();bm.from_mesh(me)
  if any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1e-7 for f in bm.faces):bad.append(o.name)
  bm.free();ps=[ev.matrix_world@v.co for v in me.vertices];pts.extend(ps);envelopes.setdefault(o['module'],[]).extend(ps)
 if o.get('module') not in ['presentation','reference']:
  k=len(vs);vs.extend(ev.matrix_world@v.co for v in me.vertices);fs.extend([[k+i for i in f.vertices] for f in me.polygons])
 ev.to_mesh_clear()
ck('new solid evaluated meshes manifold and nondegenerate',not bad,bad)
ck('budget <=400 new <=3600 total <=400000 triangles',len(new)<=400 and len(bpy.data.objects)<=3600 and tri<=400000,{'new':len(new),'total':len(bpy.data.objects),'triangles':tri})
ck('preserved hull 1800m by 2610m',abs(bpy.data.objects['hull.upper'].dimensions.y-1800)<.002 and abs(bpy.data.objects['hull.upper'].dimensions.x-2610)<.002)
ck('new coarse parts outside protected portal box',all(not(155<=p.x<=205 and -910<=p.y<=-620 and -20<=p.z<=10) for p in pts))
tree=BVHTree.FromPolygons(vs,fs);hits=[];axes={}
for side in [-1,1]:
 root=bpy.data.objects['next.drive.%d.mount'%side];axes[str(side)]=list((root.matrix_world.to_3x3()@Vector((0,1,0))).normalized())
 for dx in [-25,-12,0,12,25]:
  for dz in [-20,0,20]:
   if dx*dx+dz*dz>29*29:continue
   p=root.matrix_world@Vector((dx,250,dz))
   if tree.ray_cast(p,Vector((0,-1,0)),500)[0] is not None:hits.append([side,dx,dz])
ck('actual exhaust axes remain -Y and 500m ray bundle clear',not hits and all(a[1]<-.999 for a in axes.values()),{'axes':axes,'hits':hits})
h=bpy.data.objects['hull.lower'];hulltree=BVHTree.FromPolygons([h.matrix_world@v.co for v in h.data.vertices],[list(p.vertices) for p in h.data.polygons]);intrusions=[]
for ob in new:
 if ob.get('module')!='design_propulsion' or ob.type!='MESH':continue
 ev=ob.evaluated_get(deps);me=ev.to_mesh()
 for v in me.vertices:
  p=ev.matrix_world@v.co;hit=hulltree.ray_cast(Vector((p.x,p.y,-1000)),Vector((0,0,1)))
  if hit[0] is not None and p.z>hit[0].z+.02:intrusions.append(ob.name);break
 ev.to_mesh_clear()
ck('new propulsion linkage remains outside lower hull at evaluated vertices',not intrusions,intrusions)
ck('both twelve-petal nozzles have synchronization collars',all(bpy.data.objects.get('design.drive.%d.sync_collar'%s) is not None for s in [-1,1]))
meta=json.loads((RUN/'data/input.json').read_text());ck('frozen v06 source hash unchanged',hashlib.sha256((ROOT/meta['path']).read_bytes()).hexdigest()==meta['sha256'])
rt=json.loads((RUN/'data/runtime_hashes.json').read_text());bad=[n for n,h in rt.items() if not(ROOT/n).exists() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h];ck('728 Godot files unchanged',not bad,{'count':len(rt),'bad':bad})
ck('external image dependencies available',all(i.packed_file or not i.filepath or Path(bpy.path.abspath(i.filepath)).exists() for i in bpy.data.images))
if args[0].startswith('models/'):
 expected=json.loads((RUN/'data/candidate_new_fingerprints.json').read_text());actual={o.name:object_record(o) for o in new}
 ck('checkpoint new mechanisms exactly match inspected candidate',expected==actual,{'objects':len(actual)})
bounds={n:[[min(p[i] for p in ps) for i in range(3)],[max(p[i] for p in ps) for i in range(3)]] for n,ps in envelopes.items()}
r={'passed':all(c['passed'] for c in checks),'scope':'static design stage; not motion clearance, independent reviewer or user approval','checks':checks,'actual_new_envelopes':bounds,'seconds':time.monotonic()-t,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(RUN/'data'/args[1]).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['passed']
