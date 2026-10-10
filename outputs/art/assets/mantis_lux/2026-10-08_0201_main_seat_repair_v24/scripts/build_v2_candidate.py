"""P05 frozen correction1; actual closed source-conforming seat, no context edits."""
from pathlib import Path
import bpy,bmesh,sys,json,hashlib,math,time,resource
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).parent));from scene_records import snapshot
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());P=json.loads((RUN/'data/parameters_v2.json').read_text());R=json.loads((ROOT/'outputs/knowledge/blender_workflow/2026-10-08_0201_main_seat_repair_plan_v05/data/v2_spec_release.json').read_text());T=time.monotonic()
for item in list(I.values())+list(R.values())+list(P['fixed_seat'].values()):
 if isinstance(item,dict) and 'path' in item:assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']
assert Path(bpy.data.filepath).resolve()==(ROOT/I['candidate']['path']).resolve()
before=snapshot();members={o.name:sorted(c.name for c in o.users_collection) for o in bpy.data.objects};G=P['protected_ids'];mutable=sum(G.values(),[])
rigid_ids=G['rigid_body_only']+['B14.laser.'+kind+'.'+str(s) for kind in ['yoke','yoke_trim','trunnion','axle_cap'] for s in [-1,1]];oldmat={n:bpy.data.objects[n].matrix_world.copy() for n in rigid_ids}
for short in ['platform','yaw','pitch']:
 bpy.data.objects['B14.laser.'+short].matrix_world=Matrix.Translation(P['roots'][short]);bpy.context.view_layer.update()
D=Matrix.Translation((0,0,-6))
for n,m in oldmat.items():bpy.data.objects[n].matrix_world=D@m
bpy.context.view_layer.update()
for n in P['removed_ids']:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
# Convex intersections of independent source arrangement cells and the declared radial bands.
Q=json.loads((RUN/'data/vertical_axis_candidate_v2.json').read_text());cells=Q['fixed_seat']['cells'];cy=-788.;N=64
area=lambda p:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
signed=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
def clip(poly,domain):
 for a,b in zip(domain,domain[1:]+domain[:1]):
  out=[];side=lambda p:(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
  for p,q in zip(poly,poly[1:]+poly[:1]):
   u,v=side(p),side(q)
   if u>=-1e-8:out.append(p)
   if (u<0)!=(v<0):out.append([p[i]+(q[i]-p[i])*u/(u-v) for i in [0,1]])
  poly=[]
  for p in out:
   if not poly or math.dist(p,poly[-1])>1e-7:poly.append(p)
  if len(poly)>1 and math.dist(poly[0],poly[-1])<1e-7:poly.pop()
  if len(poly)<3 or area(poly)<1e-7:return []
 return poly
def inside(poly,p):return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=-2e-5 for a,b in zip(poly,poly[1:]+poly[:1]))
def roof(x,y):
 vals=[c['source_plane'][0]*x+c['source_plane'][1]*y+c['source_plane'][2] for c in cells if inside(c['polygon'],(x,y))];assert vals,(x,y);return max(vals)
def upper(x,y):
 r=math.hypot(x,y-cy)
 if r<=22+1e-7:return 75.3
 ry=24 if y>=cy else 36;outer=1/math.sqrt((x/r/66)**2+((y-cy)/r/ry)**2);t=max(0,min(1,(r-22)/(outer-22)));return 75.3*(1-t)+(roof(x,y)+2)*t
outer=Q['fixed_seat']['domain'];inner=[[22*math.cos(i*math.tau/N),cy+22*math.sin(i*math.tau/N)] for i in range(N)]
# Inner and outer polygon vertices have same angular index but elliptical outer points
# have different polar angles. Use interpolation of these boundaries and explicit cuts;
# upper() remains the frozen radial formula at each actual vertex.
rings=[inner]+[[[inner[i][k]*(1-t)+outer[i][k]*t for k in [0,1]] for i in range(N)] for t in [.25,.5,.75,1]]
domains=[]
for i in range(N):domains.append([[0,cy],inner[i],inner[(i+1)%N]])
for a,b in zip(rings,rings[1:]):
 for i in range(N):domains.append([a[i],b[i],b[(i+1)%N],a[(i+1)%N]])
polys=[]
for dom in domains:
 if signed(dom)<0:dom.reverse()
 for c in cells:
  p=clip(c['polygon'],dom)
  if p:polys.append(p)
assert abs(sum(area(p) for p in polys)-Q['fixed_seat']['area_m2'])<.005
# Canonical planar vertices and explicit edge split prevent T-junctions between cells.
xy=[];lookup={}
def index(p):
 key=tuple(round(v,5) for v in p)
 if key not in lookup:lookup[key]=len(xy);xy.append(list(p))
 return lookup[key]
faces2=[[index(p) for p in poly] for poly in polys];tri=[]
original_xy=list(xy)
for face in faces2:
 boundary=[]
 for ia,ib in zip(face,face[1:]+face[:1]):
  a,b=xy[ia],xy[ib];dx,dy=b[0]-a[0],b[1]-a[1];length2=dx*dx+dy*dy;seq=[(0,ia)]
  for k,p in enumerate(original_xy):
   if k in [ia,ib]:continue
   t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length2
   if 1e-6<t<1-1e-6 and abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))<=1e-5*math.sqrt(length2):seq.append((t,k))
  boundary +=[k for t,k in sorted(seq)]
 center=[sum(xy[k][i] for k in face)/len(face) for i in [0,1]];ci=index(center)
 for a,b in zip(boundary,boundary[1:]+boundary[:1]):
  if a!=b and area([xy[a],xy[b],xy[ci]])>1e-8:tri.append((a,b,ci))
# Surface normals recalculated only after the single lower sheet has been welded.
V=[(x,y,roof(x,y)+.008) for x,y in xy]+[(x,y,upper(x,y)) for x,y in xy];n=len(xy);F=[tuple(reversed(t)) for t in tri]+[tuple(i+n for i in t) for t in tri];edges={}
for t in tri:
 for a,b in zip(t,t[1:]+t[:1]):key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
assert all(v<=2 for v in edges.values())
for (a,b),count in edges.items():
 if count==1:F.append((a,b,b+n,a+n))
def replace_mesh(name,V,F,mat):
 assert name in G['editable_support'];o=bpy.data.objects[name];inv=o.matrix_world.inverted();m=bpy.data.meshes.new(name+'.P05mesh');m.from_pydata([tuple(inv@Vector(v)) for v in V],[],F);m.update();bm=bmesh.new();bm.from_mesh(m);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();o.data=m;m.materials.append(bpy.data.materials[mat]);return o
pad=replace_mesh('B14.laser.fitted_plinth',V,F,'B14.ceramic_violet')
for name in ['ext | Ceramic violet','ext | Titanium','ext | Violet edge']:pad.data.materials.append(bpy.data.materials[name])
def ring(cfg,mat):
 ri,ro=cfg['radii'];z0,z1=cfg['z'];V=[]
 for r,z in [(ro,z0),(ro,z1),(ri,z1),(ri,z0)]:V +=[(r*math.cos(i*math.tau/N),cy+r*math.sin(i*math.tau/N),z) for i in range(N)]
 F=[(j*N+i,j*N+(i+1)%N,((j+1)%4)*N+(i+1)%N,((j+1)%4)*N+i) for j in range(4) for i in range(N)];replace_mesh(cfg['id'],V,F,mat)
ring(P['foundation'],'B14.ceramic_violet');ring(P['bearing'],'B14.titanium');ring(P['inlay'],'B14.muted_bronze')
frame=P['yaw_frame'];V=[(60*math.cos(i*math.tau/N),cy+20*math.sin(i*math.tau/N),z) for z in frame['z'] for i in range(N)];F=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)];replace_mesh(frame['id'],V,F,'B14.titanium')
bpy.context.view_layer.update();after=snapshot();diff=[n for n,d in before['objects'].items() if n not in mutable and after['objects'].get(n)!=d];assert not diff,diff;assert all(after['materials'].get(n)==v for n,v in before['materials'].items());assert after['worlds']==before['worlds'];assert not(set(after['objects'])-set(before['objects']));assert all(sorted(c.name for c in bpy.data.objects[n].users_collection)==cs for n,cs in members.items() if n not in mutable)
(RUN/'workfiles').mkdir(exist_ok=True);out=RUN/'workfiles/main_seat_correction1.blend';assert not out.exists(),'Never overwrite candidate';bpy.ops.wm.save_as_mainfile(filepath=str(out))
info={'candidate':str(out.relative_to(ROOT)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'source':I['candidate'],'attempt':'P02 correction1','deleted_owned':P['removed_ids'],'non_target_differences':diff,'objects':len(after['objects']),'seat_source_cells':len(cells),'seat_planar_polygons':len(polys),'seat_lower_triangles':len(tri),'seat_boundary_edges':sum(v==1 for v in edges.values()),'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'technical_status':'saved only; independent checks not run','visual_status':'not_rendered'}
(RUN/'data/build_correction1.json').write_text(json.dumps(info,indent=2));(RUN/'data/scene_manifest_correction1.json').write_text(json.dumps({'objects':{n:{'parent':o.parent.name if o.parent else None,'collections':[c.name for c in o.users_collection],'matrix':[list(row) for row in o.matrix_world]} for n in mutable if (o:=bpy.data.objects.get(n)) is not None},'candidate_sha256':info['sha256'],'removed_owned':P['removed_ids'],'reference_only':'all other1913 source objects not assembly payload','dependencies':'retained source shader/world data; no added external assets'},indent=2));print(json.dumps(info,indent=2))
