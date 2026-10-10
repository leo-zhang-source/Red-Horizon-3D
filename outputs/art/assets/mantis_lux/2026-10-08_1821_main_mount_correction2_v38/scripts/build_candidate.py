"""P19 correction2, exactly one model execution; no repair/rebuild loop."""
from pathlib import Path
import sys,json,hashlib,math,time,resource,platform,collections
sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Matrix,Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RUN/'scripts'))
from scene_records import snapshot
D=json.loads((RUN/'data/dispatch.json').read_text());M=json.loads((ROOT/D['module_manifest']['path']).read_text());P=json.loads((ROOT/D['parameters']['path']).read_text());S=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/seat_exact_domains.json').read_text());T=time.monotonic()
for r in D['inputs']+[D['contract'],D['module_manifest']]:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
assert Path(bpy.data.filepath).resolve()==(ROOT/D['input_model']['path']).resolve()
assert not (RUN/'data/build_started.json').exists(),'One build only: previous start exists'
(RUN/'data/build_started.json').write_text(json.dumps({'assignment':D['assignment'],'P02_used':2,'reserved_not_authorized':1,'time':time.time(),'blender':bpy.app.version_string},indent=2))
owned=M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids'];before=snapshot();rawbody={n:([list(v.co) for v in bpy.data.objects[n].data.vertices],[list(p.vertices) for p in bpy.data.objects[n].data.polygons]) for n in M['body_rigid_only_ids']}
oldmat={n:bpy.data.objects[n].matrix_world.copy() for n in owned};parents={n:bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None for n in owned}
for short in ['platform','yaw','pitch']:
 bpy.data.objects['B14.laser.'+short].matrix_world=Matrix.Translation(P['roots'][short]);bpy.context.view_layer.update()
for n in M['body_rigid_only_ids']:bpy.data.objects[n].matrix_world=Matrix.Translation(P['body_delta_from_B24'])@oldmat[n]
for n in owned:
 if any(k in n for k in ['.trunnion.','.axle_cap.','.yoke_trim.']):bpy.data.objects[n].matrix_world=Matrix.Translation(P['shaft_delta_from_B24'])@oldmat[n]
bpy.context.view_layer.update()
counts={}
def replace(name,verts,faces,material):
 assert name in M['support_geometry_ids'];o=bpy.data.objects[name];inv=o.matrix_world.inverted();mesh=bpy.data.meshes.new(name+'.P19');mesh.from_pydata([inv@Vector(v) for v in verts],[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);assert all(e.is_manifold for e in bm.edges),(name,'nonmanifold construction');bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 assert bm.calc_volume(signed=True)>0,(name,'no positive volume');bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
 assert all((mesh.vertices[t.vertices[1]].co-mesh.vertices[t.vertices[0]].co).cross(mesh.vertices[t.vertices[2]].co-mesh.vertices[t.vertices[0]].co).length>1e-12 for t in mesh.loop_triangles),(name,'degenerate float32 triangle')
 o.data=mesh;mesh.materials.append(bpy.data.materials[material]);counts[name]={'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles)}
 return o
# Canonical shared planar graph. No per-cell solids, duplicate sheets or hidden
# fill. Shared coordinates differ only in representation, checked explicitly.
xy=[];faces2=[]
def xyid(p):
 matches=[i for i,q in enumerate(xy) if math.dist(p,q)<1e-8]
 if matches:return matches[0]
 xy.append(list(p));return len(xy)-1
for c in S['cells']:
 f=[]
 for p in c['polygon']:
  i=xyid(p)
  if not f or f[-1]!=i:f.append(i)
 if f[0]==f[-1]:f.pop()
 assert len(f)>=3;faces2.append(f)
original=list(xy);tri=[]
for f in faces2:
 boundary=[]
 for ia,ib in zip(f,f[1:]+f[:1]):
  a,b=xy[ia],xy[ib];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy;assert l2>0;seq=[(0,ia)]
  for k,p in enumerate(original):
   if k in [ia,ib]:continue
   t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/l2
   if 1e-10<t<1-1e-10 and abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/math.sqrt(l2)<1e-8:seq.append((t,k))
  boundary += [k for t,k in sorted(seq)]
 center=[sum(xy[k][i] for k in f)/len(f) for i in [0,1]];ci=len(xy);xy.append(center)
 for a,b in zip(boundary,boundary[1:]+boundary[:1]):assert a!=b;tri.append((a,b,ci))
def evalp(p,v):return p[0]*v[0]+p[1]*v[1]+p[2]
def inside(c,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=-1e-7*max(1,math.dist(a,b)) for a,b in zip(c['polygon'],c['polygon'][1:]+c['polygon'][:1]))
verts=[];junction_error=0
for key in ['bottom_plane','top_plane']:
 for p in xy:
  vals=[evalp(c[key],p) for c in S['cells'] if inside(c,p)];assert vals,(key,p);spread=max(vals)-min(vals);junction_error=max(junction_error,spread);assert spread<=1e-4,(key,p,spread);verts.append([*p,max(vals)])
n=len(xy);faces=[tuple(reversed(t)) for t in tri]+[tuple(i+n for i in t) for t in tri];edges=collections.Counter(tuple(sorted((a,b))) for t in tri for a,b in zip(t,t[1:]+t[:1]));assert all(v in [1,2] for v in edges.values())
for (a,b),v in edges.items():
 if v==1:faces.append((a,b,b+n,a+n))
seat=replace(P['fixed_seat']['id'],verts,faces,'B14.ceramic_violet')
for mat in ['ext | Ceramic violet','ext | Titanium','ext | Violet edge']:seat.data.materials.append(bpy.data.materials[mat])
N=64;cy=P['roots']['yaw'][1]
def ring(name,profile,mat):
 v=[(r*math.cos(i*math.tau/N),cy+r*math.sin(i*math.tau/N),z) for r,z in profile for i in range(N)];k=len(profile);f=[(j*N+i,j*N+(i+1)%N,((j+1)%k)*N+(i+1)%N,((j+1)%k)*N+i) for j in range(k) for i in range(N)];replace(name,v,f,mat)
for key in ['foundation','inlay']:
 c=P[key];ri,ro=c['radii'];a,b=c['z'];ring(c['id'],[(ri,a),(ro,a),(ro,b),(ri,b)],c['material'])
c=P['bearing'];ring(c['id'],c['cross_section_radius_z'],c['material'])
c=P['yaw_frame'];rx,ry=c['ellipse'];v=[(rx*math.cos(i*math.tau/N),cy+ry*math.sin(i*math.tau/N),z) for z in c['z'] for i in range(N)];f=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)];replace(c['id'],v,f,c['material'])
c=P['yokes'];profile=c['yz_profile'];k=len(profile)
for name,(a,b) in zip(c['ids'],c['x_intervals']):
 v=[(x,y,z) for x in [a,b] for y,z in profile];f=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)];replace(name,v,f,c['material'])
bpy.context.view_layer.update();after=snapshot();diff=[n for n in M['protected_non_target_ids'] if before['objects'][n]!=after['objects'].get(n)];assert not diff,diff
assert before['materials']==after['materials'];assert before['worlds']==after['worlds'];assert before['presentation']==after['presentation'];assert set(before['objects'])==set(after['objects']);assert len(bpy.data.objects)==1938
for n,(v,f) in rawbody.items():assert v==[list(t.co) for t in bpy.data.objects[n].data.vertices] and f==[list(t.vertices) for t in bpy.data.objects[n].data.polygons]
for n in owned:assert parents[n]==(bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None)
(RUN/'data/source_snapshot.json').write_text(json.dumps(before));(RUN/'data/candidate_snapshot_before_save.json').write_text(json.dumps(after))
(RUN/'workfiles').mkdir(exist_ok=True);out=RUN/'workfiles/main_mount_correction2.blend';assert not out.exists();save_t=time.monotonic();bpy.ops.wm.save_as_mainfile(filepath=str(out));save_s=time.monotonic()-save_t
info={'assignment':D['assignment'],'candidate':str(out.relative_to(ROOT)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'source':D['input_model'],'P02_used':2,'remaining_reserved_not_authorized':1,'objects':1938,'protected_unchanged':len(M['protected_non_target_ids']),'rebuilt_mesh_counts':counts,'shared_source_plane_max_representation_difference':junction_error,'save_seconds':save_s,'script_seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'blender':bpy.app.version_string,'binary':bpy.app.binary_path,'system':platform.platform(),'processor':platform.processor(),'render_engine':bpy.context.scene.render.engine,'status':'saved candidate; actual independent checks and visual review not yet run'}
(RUN/'data/build_result.json').write_text(json.dumps(info,indent=2));print(json.dumps(info,indent=2))
