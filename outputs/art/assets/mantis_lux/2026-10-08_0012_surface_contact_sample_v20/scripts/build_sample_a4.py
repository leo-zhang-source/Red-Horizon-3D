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
(RUN/'data/source_snapshot_a4.json').write_text(json.dumps(source));bpy.ops.wm.open_mainfile(filepath=str(R3));bpy.context.view_layer.update();before=snapshot();(RUN/'data/r3_snapshot_a4.json').write_text(json.dumps(before))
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
# Complete projected upper envelope: original triangle edges AND plane-switch lines.
def plane_from(f):
 a,b,c=[vv[i] for i in f];nn=(b-a).cross(c-a)
 if abs(nn.z)<1e-8:return None
 return (-nn.x/nn.z,-nn.y/nn.z,nn.dot(a)/nn.z)
def zval(eq,x,y):return eq[0]*x+eq[1]*y+eq[2]
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def clip(subject,bounds):
 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(bounds,bounds[1:]+bounds[:1]))<0:bounds=bounds[::-1]
 out=subject
 for a,b in zip(bounds,bounds[1:]+bounds[:1]):
  prevs=out;out=[]
  if not prevs:break
  prev=prevs[-1];fp=cross(a,b,prev)
  for cur in prevs:
   fc=cross(a,b,cur)
   if (fc>=0)!=(fp>=0):
    t=fp/(fp-fc);out.append((prev[0]+(cur[0]-prev[0])*t,prev[1]+(cur[1]-prev[1])*t))
   if fc>=0:out.append(cur)
   prev,fp=cur,fc
 return out
metrics={};modcoll=bpy.data.collections.new('B20_RIGHT_SHIELD_MODULE');bpy.context.scene.collection.children.link(modcoll)
for name in edit:
 poly=PAR[name];lo=[min(p[i] for p in poly) for i in range(2)];hi=[max(p[i] for p in poly) for i in range(2)];center=[(lo[i]+hi[i])/2 for i in range(2)];scale=max(hi[i]-lo[i] for i in range(2));sourcefaces=[]
 for f in ff:
  eq=plane_from(f)
  if eq is None:continue
  pp=[(float(vv[i].x),float(vv[i].y)) for i in f]
  if any(max(p[i] for p in pp)<lo[i] or min(p[i] for p in pp)>hi[i] for i in range(2)):continue
  area=abs(cross(*pp))
  if area<1e-6:continue
  sourcefaces.append((pp,eq))
 pts=[];idx={};edges=set()
 def point(p):
  key=tuple(round((p[i]-center[i])/scale,9) for i in range(2))
  if key not in idx:idx[key]=len(pts);pts.append(Vector(key))
  return idx[key]
 def edge(a,b):
  ia,ib=point(a),point(b)
  if ia!=ib:edges.add(tuple(sorted((ia,ib))))
 for pp in [poly]+[x[0] for x in sourcefaces]:
  for a,b in zip(pp,pp[1:]+pp[:1]):edge(a,b)
 switches=0
 for ai,(aa,ea) in enumerate(sourcefaces):
  for bb,eb in sourcefaces[ai+1:]:
   if any(max(p[i] for p in aa)<min(p[i] for p in bb) or max(p[i] for p in bb)<min(p[i] for p in aa) for i in range(2)):continue
   overlap=clip(aa,bb)
   if len(overlap)<3:continue
   dz=lambda p:zval(ea,*p)-zval(eb,*p)
   vals=[dz(p) for p in overlap]
   if max(vals)-min(vals)<1e-5 or min(vals)>1e-6 or max(vals)<-1e-6:continue
   cuts=[]
   for a,b in zip(overlap,overlap[1:]+overlap[:1]):
    za,zb=dz(a),dz(b)
    if abs(za)<1e-7:cuts.append(a)
    if za*zb<0:
     t=za/(za-zb);cuts.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
   if len(cuts)>=2:
    _,a,b=max(((a[0]-b[0])**2+(a[1]-b[1])**2,a,b) for a in cuts for b in cuts);edge(a,b);switches+=1
 xy,ee,faces,_,_,_=delaunay_2d_cdt(pts,list(edges),[],0,0.0005/scale)
 xy=[(float(p.x)*scale+center[0],float(p.y)*scale+center[1]) for p in xy];tri=[];planes=[]
 for f in faces:
  cc=tuple(sum(xy[i][j] for i in f)/3 for j in range(2))
  if not inside(cc,poly):continue
  if cross(*(xy[i] for i in f))<0:f=list(reversed(f))
  if abs(cross(*(xy[i] for i in f)))<1e-9:continue
  available=[]
  for pp,eq in sourcefaces:
   sign=1 if cross(*pp)>0 else -1
   if all(sign*cross(a,b,cc)>=-1e-5 for a,b in zip(pp,pp[1:]+pp[:1])):available.append(eq)
  assert available,('No source face',cc)
  eq=max(available,key=lambda eq:zval(eq,*cc));tri.append(tuple(f));planes.append(eq)
 # Shared coordinates can have distinct real source elevations at a step.
 levels={}
 for f,eq in zip(tri,planes):
  for i in f:levels.setdefault(i,[]).append(zval(eq,*xy[i])+PAR['contact_offset'])
 canonical={}
 for i,zs in levels.items():
  groups=[]
  for z in sorted(zs):
   if groups and abs(z-groups[-1][-1])<.0008:groups[-1].append(z)
   else:groups.append([z])
  canonical[i]=[sum(g)/len(g) for g in groups]
 verts=[];nodeids={}
 def node(i,z):
  zz=min(canonical[i],key=lambda a:abs(a-z));key=(i,zz)
  if key not in nodeids:nodeids[key]=len(verts);verts.append((*xy[i],zz))
  return nodeids[key]
 fs=[];edgesides={};tri_nodes=[]
 for f,eq in zip(tri,planes):
  nodes=tuple(node(i,zval(eq,*xy[i])+PAR['contact_offset']) for i in f);fs.append(nodes);tri_nodes.append(nodes)
  for j,(a,b) in enumerate(zip(f,f[1:]+f[:1])):edgesides.setdefault(tuple(sorted((a,b))),[]).append((a,b,nodes[j],nodes[(j+1)%3]))
 risers=0
 for ed,uses in edgesides.items():
  assert len(uses)<=2
  if len(uses)!=2:continue
  a,b,na,nb=uses[0];c,d,nc,nd=uses[1];
  if not(a==d and b==c):
   (RUN/'data/a4_edge_failure.json').write_text(json.dumps({'object':name,'edge':ed,'uses':uses,'xy':xy,'triangles':tri},indent=2));raise RuntimeError('CDT duplicate edge orientation')
  face=[nb,na,nd,nc];clean=[]
  for i in face:
   if not clean or i!=clean[-1]:clean.append(i)
  if len(clean)>1 and clean[0]==clean[-1]:clean.pop()
  if len(set(clean))>=3:fs.append(tuple(clean));risers+=1
 # Split vertical riser edges at intermediate levels to avoid T junctions.
 vlevel={}
 for i,v in enumerate(verts):vlevel.setdefault((v[0],v[1]),[]).append((v[2],i))
 split=[]
 for f in fs:
  out=[]
  for a,b in zip(f,f[1:]+f[:1]):
   out.append(a);va,vb=verts[a],verts[b]
   if va[:2]==vb[:2] and abs(va[2]-vb[2])>.0001:
    mid=[(z,i) for z,i in vlevel[va[:2]] if min(va[2],vb[2])+1e-5<z<max(va[2],vb[2])-1e-5];out.extend(i for z,i in sorted(mid,reverse=vb[2]<va[2]))
  split.append(out)
 ob=bpy.data.objects[name];oldmesh=ob.data;mesh=bpy.data.meshes.new(name+'.source_envelope');mesh.from_pydata(verts,[],split);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.00001);bm.to_mesh(mesh);bm.free()
 for m in oldmesh.materials:mesh.materials.append(m)
 # Retain original unused material datablocks in unused target slots without changing face assignment.
 for mn in ['ext | Ceramic violet','ext | Titanium']:
  if mn not in [m.name for m in mesh.materials]:mesh.materials.append(bpy.data.materials[mn])
 ob.data=mesh
 for m in list(ob.modifiers):ob.modifiers.remove(m)
 solid=ob.modifiers.new('Outward plate thickness original bearing preserved','SOLIDIFY');solid.thickness=PAR['thickness'];solid.offset=1;solid.use_even_offset=True
 for c in list(ob.users_collection):c.objects.unlink(ob)
 modcoll.objects.link(ob)
 metrics[name]={'original_bearing_vertices':len(mesh.vertices),'original_bearing_faces':len(mesh.polygons),'footprint':poly,'thickness':PAR['thickness'],'contact_offset':PAR['contact_offset'],'source_faces':len(sourcefaces),'plane_switch_constraints':switches,'risers':risers,'cdt_constraints':len(edges),'planar_numerical_merge_m':0.0005}
bpy.context.view_layer.update()
# Assert non-target protection before any output save.
after=snapshot();non=[n for n in before['objects'] if n not in edit];changed=[n for n in non if before['objects'][n]!=after['objects'].get(n)]
assert not changed,changed
assert before['materials']==after['materials'],'Material data changed'
assert before['worlds']==after['worlds'],'World data changed'
assert initial_hashes=={str(p.relative_to(ROOT)):sha(p) for p in [BASE,R3]}
path=RUN/'workfiles/candidate_a4.blend';t=time.monotonic();bpy.ops.wm.save_as_mainfile(filepath=str(path));save_sec=time.monotonic()-t
report={'input_hashes':initial_hashes,'candidate':str(path.relative_to(ROOT)),'sha256':sha(path),'restore_ids':restore,'edited':metrics,'non_target_count':len(non),'non_target_changed':changed,'objects':len(bpy.data.objects),'timing':{'total_seconds':time.monotonic()-T,'save_seconds':save_sec,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'status':'built_pending_independent_author_check','environment':{'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'renderer':bpy.context.scene.render.engine}}
(RUN/'data/build_a4.json').write_text(json.dumps(report,indent=2));(RUN/'data/restore_manifest_a4.json').write_text(json.dumps({'source':str(BASE.relative_to(ROOT)),'source_sha256':initial_hashes[str(BASE.relative_to(ROOT))],'ids':restore,'source_records':restore_meta,'restored_records':restored,'alteration':'none; original materials reused, source parents preserved'},indent=2));print(json.dumps(report))
