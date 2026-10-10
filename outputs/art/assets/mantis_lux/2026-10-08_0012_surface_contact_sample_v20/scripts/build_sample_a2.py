"""Only restore22 unchanged and reconstruct two right shield solids; never save inputs."""
import sys,json,time,resource,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene_records import *
import bmesh
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text());REL=I['release'];PAR=json.loads((RUN/'data/parameters.json').read_text());BASE=ROOT/I['source_inputs']['baseline']['path'];R3=ROOT/next(x['path'] for x in I['source_inputs']['candidate_inventory'] if x['path'].endswith('r3.blend'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();initial_hashes={str(p.relative_to(ROOT)):sha(p) for p in [BASE,R3]}
# Command opens source v06. Capture immutable source metadata first.
assert Path(bpy.data.filepath)==BASE
source=snapshot();restore=REL['restore_unchanged_ids'];edit=REL['editable_geometry_ids'];restore_meta={n:record(bpy.data.objects[n]) for n in restore}
(RUN/'data/source_snapshot_a2.json').write_text(json.dumps(source));bpy.ops.wm.open_mainfile(filepath=str(R3));bpy.context.view_layer.update();before=snapshot();(RUN/'data/r3_snapshot_a2.json').write_text(json.dumps(before))
existing=set(bpy.data.objects.keys());matnames=set(bpy.data.materials.keys());assert all(n not in existing for n in restore)
with bpy.data.libraries.load(str(BASE),link=False) as (a,b):b.objects=list(restore)
restcoll=bpy.data.collections.new('B20_RESTORE_SOURCE22');bpy.context.scene.collection.children.link(restcoll)
for o in b.objects:restcoll.objects.link(o)
for n in restore:
 o=bpy.data.objects[n];meta=restore_meta[n]
 if meta['parent']:o.parent=bpy.data.objects[meta['parent']]
 if hasattr(o.data,'materials'):
  for j,mn in enumerate(meta['materials']):o.data.materials[j]=bpy.data.materials[mn] if mn else None
# No outside parent dependency is expected for the fixed22 set; fail rather than silently append a second hull.
assert set(bpy.data.objects.keys())-existing==set(restore)
for m in list(bpy.data.materials):
 if m.name not in matnames and m.users==0:bpy.data.materials.remove(m)
bpy.context.view_layer.update();restored={n:record(bpy.data.objects[n]) for n in restore};assert restored==restore_meta,'Restored22 differs from source'
# Full evaluated upper shell including original source repair, in world metres.
vv=[];ff=[]
for name in ['hull.upper','ext.repair_skin.upper']:
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();off=len(vv);vv.extend(o.matrix_world@v.co for v in m.vertices);ff.extend(tuple(off+i for i in t.vertices) for t in m.loop_triangles);e.to_mesh_clear()
bvh=BVHTree.FromPolygons(vv,ff,all_triangles=True)
def hit(x,y):
 p,n,i,d=bvh.ray_cast(Vector((x,y,2000)),Vector((0,0,-1)),4000)
 if p is None:raise RuntimeError('No complete source surface at '+str((x,y)))
 return p,i

def inside(p,poly):
 # Standard ray crossing; centroid never intentionally sits on the outer edge.
 x,y=p;odd=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:odd=not odd
 return odd
metrics={};modcoll=bpy.data.collections.new('B20_RIGHT_SHIELD_MODULE');bpy.context.scene.collection.children.link(modcoll)
for name in edit:
 poly=PAR[name];lo=[min(p[i] for p in poly) for i in range(2)];hi=[max(p[i] for p in poly) for i in range(2)]
 pts=[Vector(p) for p in poly];edges=[(j,(j+1)%len(poly)) for j in range(len(poly))]
 # All relevant source projected edges constrain the triangulation, including repair boundary.
 for f in ff:
  tri=[vv[i] for i in f]
  if any(max(p[i] for p in tri)<lo[i]-1e-5 or min(p[i] for p in tri)>hi[i]+1e-5 for i in range(2)):continue
  if abs((tri[1]-tri[0]).cross(tri[2]-tri[0]).z)<1e-8:continue
  k=len(pts);pts.extend(Vector((p.x,p.y)) for p in tri);edges.extend([(k,k+1),(k+1,k+2),(k+2,k)])
 xy,ee,faces,_,_,_=delaunay_2d_cdt(pts,edges,[],0,PAR['cdt_epsilon'])
 tri=[]
 for f in faces:
  assert len(f)==3
  c=sum((xy[i] for i in f),Vector((0,0)))/3
  if inside(c,poly):
   a,b,c2=[xy[i] for i in f]
   if abs((b-a).cross(c2-a))<1e-7:continue
   tri.append(tuple(f if (b-a).cross(c2-a)>0 else reversed(f)))
 used=sorted({i for f in tri for i in f});remap={x:i for i,x in enumerate(used)};verts=[]
 for i in used:
  p,fi=hit(*xy[i]);verts.append((xy[i].x,xy[i].y,p.z+PAR['contact_offset']))
 N=len(verts);verts.extend((x,y,z+PAR['thickness']) for x,y,z in verts[:]);bottom=[tuple(remap[i] for i in f) for f in tri]
 fs=[tuple(reversed(f)) for f in bottom]+[tuple(i+N for i in f) for f in bottom];edgeuse={}
 for f in bottom:
  for a,b in zip(f,f[1:]+f[:1]):edgeuse.setdefault(tuple(sorted((a,b))),[]).append((a,b))
 for key,uses in edgeuse.items():
  assert len(uses)<=2
  if len(uses)==1:
   a,b=uses[0];fs.append((a,b,b+N,a+N))
 ob=bpy.data.objects[name];old=ob.data;mesh=bpy.data.meshes.new(name+'.contact_solid');mesh.from_pydata(verts,[],fs);mesh.update()
 for m in old.materials:mesh.materials.append(m)
 ob.data=mesh
 for m in list(ob.modifiers):ob.modifiers.remove(m)
 # Geometry contains all actual thickness; no Solidify/Bevel can change bearing surface.
 for c in list(ob.users_collection):c.objects.unlink(ob)
 modcoll.objects.link(ob)
 metrics[name]={'vertices':len(verts),'triangles_surface':len(bottom),'bearing_polygon_indices':list(range(len(bottom))),'footprint':poly,'thickness':PAR['thickness'],'contact_offset':PAR['contact_offset'],'cdt_vertices':len(xy),'constraints':len(edges)}
bpy.context.view_layer.update()
# Assert non-target protection before any output save.
after=snapshot();non=[n for n in before['objects'] if n not in edit];changed=[n for n in non if before['objects'][n]!=after['objects'].get(n)]
assert not changed,changed
assert before['materials']==after['materials'],'Material data changed'
assert before['worlds']==after['worlds'],'World data changed'
assert initial_hashes=={str(p.relative_to(ROOT)):sha(p) for p in [BASE,R3]}
path=RUN/'workfiles/candidate_a2.blend';t=time.monotonic();bpy.ops.wm.save_as_mainfile(filepath=str(path));save_sec=time.monotonic()-t
report={'input_hashes':initial_hashes,'candidate':str(path.relative_to(ROOT)),'sha256':sha(path),'restore_ids':restore,'edited':metrics,'non_target_count':len(non),'non_target_changed':changed,'objects':len(bpy.data.objects),'timing':{'total_seconds':time.monotonic()-T,'save_seconds':save_sec,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'status':'built_pending_independent_author_check','environment':{'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'renderer':bpy.context.scene.render.engine}}
(RUN/'data/build_a2.json').write_text(json.dumps(report,indent=2));(RUN/'data/restore_manifest.json').write_text(json.dumps({'source':str(BASE.relative_to(ROOT)),'source_sha256':initial_hashes[str(BASE.relative_to(ROOT))],'ids':restore,'source_records':restore_meta,'restored_records':restored,'alteration':'none; original materials reused, source parents preserved'},indent=2));print(json.dumps(report))
