"""P02 permitted root layout, protected rigid optical group, localized supports; all others immutable."""
from pathlib import Path
import sys,json,math,time,hashlib,resource
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from scene_records import snapshot
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());T=time.monotonic();label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'l0'
for r in [I['baseline'],I['candidate'],I['planning_contract'],I['design_brief'],I['A_decision']]+I['design_references']:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
# Source roof read only, copied into numeric triangles before returning to R3.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']))
vs=[];fs=[]
for name in ['hull.upper','ext.repair_skin.upper']:
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();off=len(vs);vs.extend([e.matrix_world@v.co for v in m.vertices]);fs.extend([tuple(off+i for i in f.vertices) for f in m.loop_triangles]);e.to_mesh_clear()
roof=BVHTree.FromPolygons(vs,fs,all_triangles=True)
def zroof(x,y):
 p=roof.ray_cast(Vector((x,y,3000)),Vector((0,0,-1)),6000)[0]
 if p is None:raise RuntimeError('Required bearing support has no roof at '+str((x,y)))
 return p.z
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));before=snapshot();(RUN/'data/source_snapshot.json').write_text(json.dumps(before,separators=(',',':')))
C=bpy.data.collections.new('B21_MAIN_GUN');bpy.context.scene.collection.children.link(C)
NEW='B21.laser.support.';owned=[]
# Keep protected optical meshes and materials; one common world rigid translation.
original_optics={n:bpy.data.objects[n].matrix_world.copy() for n in I['groups']['rigid_body_only']}
for name,xyz in [('B14.laser.platform',(0,-786,64.132)),('B14.laser.yaw',(0,-786,87)),('B14.laser.pitch',(0,-736,136))]:
 bpy.data.objects[name].matrix_world=Matrix.Translation(xyz);bpy.context.view_layer.update()
rigid_delta=Matrix.Translation((0,0,136-159.1856689453125))
for n,m in original_optics.items():bpy.data.objects[n].matrix_world=rigid_delta@m
bpy.context.view_layer.update()
for n in I['groups']['interface_roots']+I['groups']['rigid_body_only']:
 o=bpy.data.objects[n]
 for c in list(o.users_collection):c.objects.unlink(o)
 C.objects.link(o)

def mesh(name,V,F,material,parent=None):
 old=bpy.data.objects.get(name)
 if old is None:
  assert name.startswith(NEW);old=bpy.data.objects.new(name,bpy.data.meshes.new(name+'.initial_mesh'));C.objects.link(old);old.parent=parent;old['asset_id']=name;old['module']='weapon_support_sample'
 else:
  assert name in I['groups']['editable_support']
  for c in list(old.users_collection):c.objects.unlink(old)
  C.objects.link(old)
 bpy.context.view_layer.update()
 inv=old.matrix_world.inverted();m=bpy.data.meshes.new(name+'.layout_mesh');m.from_pydata([tuple(inv@Vector(v)) for v in V],[],F);m.update()
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0002);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.00001);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();old.data=m
 m.materials.append(bpy.data.materials[material]);owned.append(name);return old
purple='B14.ceramic_violet';dark='B14.titanium';bronze='B14.muted_bronze';parent=bpy.data.objects['B14.laser.platform'];Y=-786.;Z=92.1856689453125;PIV=136.;PY=Y+50
# Clip actual source triangles to a wide, thin load-spreading contact pad.
foot=[(-82,Y-18),(-66,Y-28),(66,Y-28),(82,Y-18),(78,Y+18),(62,Y+28),(-62,Y+28),(-78,Y+18)]
def clip(poly):
 for a,b in zip(foot,foot[1:]+foot[:1]):
  result=[]
  def side(p):return (b[0]-a[0])*(p.y-a[1])-(b[1]-a[1])*(p.x-a[0])
  for p,q in zip(poly,poly[1:]+poly[:1]):
   u,v=side(p),side(q)
   if u>=-1e-7:result.append(p)
   if (u<0)!=(v<0):result.append(p+(q-p)*(u/(u-v)))
  poly=result
  if len(poly)<3:break
 return poly
verts=[];triangles=[];lookup={}
def index(p):
 k=tuple(round(c,4) for c in p)
 if k not in lookup:lookup[k]=len(verts);verts.append(tuple(p))
 return lookup[k]
for f in fs:
 poly=clip([vs[i].copy() for i in f])
 if len(poly)<3:continue
 c=sum(poly,Vector())/len(poly)
 if abs(c.z-zroof(c.x,c.y))>.02:continue
 ids=[index(p) for p in poly]
 for k in range(1,len(ids)-1):
  a,b,c0=[Vector(verts[j]) for j in [ids[0],ids[k],ids[k+1]]]
  if (b-a).cross(c0-a).length>1e-6:triangles.append((ids[0],ids[k],ids[k+1]))
assert triangles
# Weld the actual lower sheet BEFORE extrusion. Otherwise near-identical source
# shared edges can each grow a wall and later welding leaves a 3-face internal edge.
bm=bmesh.new();bv=[bm.verts.new(v) for v in verts]
for tri in triangles:
 try:bm.faces.new([bv[j] for j in tri])
 except ValueError:pass
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.002)
bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.00001)
bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.verts.index_update()
verts=[tuple(v.co) for v in bm.verts];triangles=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
edges={}
for tri in triangles:
 for a,b in zip(tri,tri[1:]+tri[:1]):edges[tuple(sorted((a,b)))]=edges.get(tuple(sorted((a,b))),0)+1
V=[(x,y,z+.008) for x,y,z in verts]+[(x,y,z+3.008) for x,y,z in verts];n=len(verts);F=list(triangles)+[tuple(i+n for i in reversed(t)) for t in triangles]
for (a,b),count in edges.items():
 if count==1:F.append((a,b,b+n,a+n))
pad=mesh('B14.laser.fitted_plinth',V,F,purple);pad['support_role']='load-spreading pad; entire lower face is bearing';pad['contact_offset_m']=.008
# Annular bearing: low thin stack, center void is reserved rotating feed-through.
def ring(name,rin,rout,z0,z1,mat,N=64):
 V=[]
 for r,z in [(rout,z0),(rout,z1),(rin,z1),(rin,z0)]:V.extend([(r*math.cos(i*math.tau/N),Y+r*math.sin(i*math.tau/N),z) for i in range(N)])
 F=[]
 for j in range(4):
  for i in range(N):F.append((j*N+i,j*N+(i+1)%N,((j+1)%4)*N+(i+1)%N,((j+1)%4)*N+i))
 return mesh(name,V,F,mat)
ring('B14.laser.foundation',9,32,81,83,purple)
ring('B14.laser.bearing',9,28,83,86,dark)
ring('B14.laser.bearing_inlay',26,28,86,87,bronze)
# Two short wide cheeks in four source-owned segments; no long stand-off legs.
for sign in [-1,1]:
 for part,ya,yb in [('fore',-18,8),('aft',8,26)]:
  xa,xb=sign*20-13,sign*20+13;corners=[(xa,Y+ya),(xb,Y+ya),(xb,Y+yb),(xa,Y+yb)]
  V=[(x,y,zroof(x,y)+1.0) for x,y in corners]+[(x,y,82) for x,y in corners]
  mesh('B15.laser.support.'+part+'_web.'+str(sign),V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],dark)
# Rotating transverse bridge gives wide U-arm feet a broad path into compact bearing.
V=[(x,Y+y,z) for z in [86.8,93] for x,y in [(-61,-15),(61,-15),(61,15),(-61,15)]]
mesh(NEW+'yaw_bridge',V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],dark,bpy.data.objects['B14.laser.yaw'])
# U arms contain actual coaxial bores; inside surfaces remain outside protected optical hull.
outline=[(-18,93),(18,93),(64,121),(66,145),(50,157),(31,151),(-18,111)]
def outer_ray(a):
 dy,dz=math.cos(a),math.sin(a);best=None
 for (y0,z0),(y1,z1) in zip(outline,outline[1:]+outline[:1]):
  u,v=y1-y0,z1-z0;det=dy*(-v)-(-u)*dz
  if abs(det)<1e-10:continue
  rhs_y=y0-50;rhs_z=z0-PIV;t=(rhs_y*(-v)+u*rhs_z)/det;q=(dy*rhs_z-dz*rhs_y)/det
  if t>0 and -1e-7<=q<=1+1e-7:best=t if best is None else min(best,t)
 assert best is not None
 return best
N=64
for s in [-1,1]:
 V=[]
 for x,inner in [(s*50,False),(s*60,False),(s*60,True),(s*50,True)]:
  for i in range(N):
   a=i*math.tau/N;r=10.2 if inner else outer_ray(a);V.append((x,PY+r*math.cos(a),PIV+r*math.sin(a)))
 F=[]
 for j in range(4):
  for i in range(N):F.append((j*N+i,j*N+(i+1)%N,((j+1)%4)*N+(i+1)%N,((j+1)%4)*N+i))
 mesh('B14.laser.yoke.'+str(s),V,F,dark)
 def axle_ring(name,rin,rout,x0,x1,mat):
  V=[]
  for x,r in [(x0,rout),(x1,rout),(x1,rin),(x0,rin)]:
   V.extend([(s*x,PY+r*math.cos(i*math.tau/N),PIV+r*math.sin(i*math.tau/N)) for i in range(N)])
  return mesh(name,V,F,mat)
 axle_ring('B14.laser.yoke_trim.'+str(s),10.1,18,59.5,62,bronze)
 axle_ring('B14.laser.trunnion.'+str(s),2.5,10,33,64,dark)
 axle_ring('B14.laser.axle_cap.'+str(s),2.5,14,62.2,66,bronze)
# Keep three original unused legacy shaders through save/reopen without changing
# their properties. Inactive slots belong only to the allowed pad mesh.
for matname in ['ext | Ceramic violet','ext | Titanium','ext | Violet edge']:
 pad.data.materials.append(bpy.data.materials[matname])
pad['inactive_material_archive_slots']='1..3 preserve original legacy datablocks, no face uses these slots'
bpy.context.view_layer.update()
after=snapshot();unexpected=[n for n,d in before['objects'].items() if n not in I['mutable_ids'] and after['objects'].get(n)!=d];assert not unexpected,unexpected
assert all(after['materials'].get(n)==v for n,v in before['materials'].items());assert after['worlds']==before['worlds']
assert all(n in I['mutable_ids'] or n.startswith(NEW) for n in set(after['objects'])-set(before['objects']))
manifest={'allowed_existing':I['mutable_ids'],'new_ids':[n for n in owned if n.startswith(NEW)],'deliverable_collection':C.name,'reference_only':'All other R3 objects and collections; exclude from assembly','contact_objects':['B14.laser.fitted_plinth'],'contact_footprint_world_xy':foot,'noncontact_cantilever':'U-arm bridge is a rotating cross-member, supported centrally by compact bearing and broad short cheeks','supply_route':{'status':'reserved centerline and axle bore; full routed conduit not built','yaw_center':[0,Y,87],'U_arm_entry':[[s*55,Y,93] for s in [-1,1]],'axle_bore_radius':2.5,'pitch_center':[0,PY,PIV]},'historical_visual_repairs':3,'new_method_attempt':int(label[1:]),'model_label':label}
(RUN/'data'/('manifest_'+label+'.json')).write_text(json.dumps(manifest,indent=2))
out=RUN/'workfiles'/('main_seating_'+label+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(out))
(RUN/'data'/('build_'+label+'.json')).write_text(json.dumps({'candidate':str(out.relative_to(ROOT)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'owned':owned,'unexpected_non_target':unexpected,'contact_triangles':len(triangles)},indent=2))
print('BUILD_DONE',out)
