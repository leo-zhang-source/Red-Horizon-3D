"""Authorized A global blockout: large forms/interfaces only, rebuilt from v06."""
import sys,time,resource,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
start=time.monotonic()
contract=json.loads((RUN/'data/task_contract.json').read_text())
source=ROOT/contract['input']['path']
assert hashlib.sha256(source.read_bytes()).hexdigest()==contract['input']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update()
assert not any(o.parent and o.parent.name in contract['removed_source_objects'] for o in bpy.data.objects if o.name in contract['protected_source_objects'])
anchors={n:list(bpy.data.objects[n].matrix_world.translation) for n in ['weapon.0.mount','weapon.1.mount','laser.mount']}
for n in contract['removed_source_objects']:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
def tree(name):
    vv=[];ff=[]
    for obname in [name,'ext.repair_skin.'+name.split('.')[-1]]:
        o=bpy.data.objects.get(obname)
        if o is None:continue
        k=len(vv);vv.extend(o.matrix_world@v.co for v in o.data.vertices)
        o.data.calc_loop_triangles()
        ff.extend([k+i for i in p.vertices] for p in o.data.loop_triangles)
    return BVHTree.FromPolygons(vv,ff)
upper,lower=tree('hull.upper'),tree('hull.lower')
def surf(x,y,top=True):
    hit=(upper if top else lower).ray_cast(Vector((x,y,1200 if top else -1200)),Vector((0,0,-1 if top else 1)))
    return hit[0].z if hit[0] is not None else None
def require_top(x,y):
    z=surf(x,y);assert z is not None,('outside hull',x,y);return z
P=mat('BO | Ceramic violet',(.185,.115,.275),.38)
P2=mat('BO | Ceramic secondary',(.225,.153,.320),.33)
G=mat('BO | Bronze restrained',(.32,.225,.115),.72)
D=mat('BO | Graphite',(.033,.043,.063),.64)
S=mat('BO | Titanium',(.19,.23,.27),.7)
R=mat('BO | Core red',(.8,.045,.07),.28,1.8)
C=mat('BO | Drive cyan',(.015,.62,.9),.2,2.2)
L=mat('BO | Red lens',(.34,.014,.038),.6,.3)
L.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.23
def nm(n,v,f,m,mod,parent=None,smooth=False):
    o=mesh(n,v,f,m,mod)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    if parent:o.parent=parent;o.matrix_parent_inverse=Matrix.Identity(4)
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    return o
def surface_solid(n,coords,quads,m,mod,offset=3,thickness=3):
    top=[(x,y,require_top(x,y)+offset) for x,y in coords];v=top+[(x,y,z-thickness) for x,y,z in top];N=len(top)
    count={};direct={}
    for f in quads:
        for a,b in zip(f,f[1:]+f[:1]):key=tuple(sorted((a,b)));count[key]=count.get(key,0)+1;direct[key]=(a,b)
    faces=quads+[tuple(i+N for i in reversed(f)) for f in quads]
    faces += [(a,b,b+N,a+N) for key,(a,b) in direct.items() if count[key]==1]
    return nm(n,v,faces,m,mod)
def ellipse_ring(n,x,y,z,rx,rz,ix,iz,depth,m,mod,parent=None):
    N=48;v=[(x+a*math.cos(i*math.tau/N),y+dy,z+b*math.sin(i*math.tau/N)) for dy,a,b in [(-depth/2,rx,rz),(-depth/2,ix,iz),(depth/2,rx,rz),(depth/2,ix,iz)] for i in range(N)]
    f=[]
    for i in range(N):
        j=(i+1)%N;f.extend([(i,j,2*N+j,2*N+i),(N+j,N+i,3*N+i,3*N+j),(i,N+i,N+j,j),(2*N+j,3*N+j,3*N+i,2*N+i)])
    return nm(n,v,f,m,mod,parent,True)
def ydisc(n,loc,r,h,m,mod,parent=None,nseg=32):
    o=cyl(n,loc,r,h,m,mod,parent,nseg);o.rotation_euler.x=math.pi/2;return o

# Surface method 2: intersect armor outlines with actual existing upward hull
# triangles. The new surface copies each source plane exactly, avoiding sampled
# facets crossing into the protected hull. Original meshes remain read-only.
source_triangles=[]
for obname in ['hull.upper','ext.repair_skin.upper']:
    ob=bpy.data.objects.get(obname)
    if ob is None:continue
    ob.data.calc_loop_triangles()
    for tri in ob.data.loop_triangles:
        pts=[ob.matrix_world@ob.data.vertices[i].co for i in tri.vertices]
        normal=(pts[1]-pts[0]).cross(pts[2]-pts[0])
        if abs(normal.z)<=1e-7:continue
        center=sum(pts,Vector())/3;z=surf(center.x,center.y)
        if z is not None and abs(center.z-z)<.02:source_triangles.append(pts)
assert source_triangles
def clip_edge(poly,a,b):
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        dp=(b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x)
        dq=(b.x-a.x)*(q.y-a.y)-(b.y-a.y)*(q.x-a.x)
        if dp>=-1e-7:out.append(p)
        if (dp>1e-7 and dq< -1e-7) or (dp< -1e-7 and dq>1e-7):out.append(p+(q-p)*(dp/(dp-dq)))
    return out
def clipped_armor(name,outline,m):
    outline_vectors=[Vector((x,y,0)) for x,y in outline]
    raw_clips=tessellate_polygon([outline_vectors])
    clips=[[outline_vectors[v] if isinstance(v,int) else v for v in tri] for tri in raw_clips]
    verts=[];faces=[]
    for clip in clips:
        if (clip[1]-clip[0]).cross(clip[2]-clip[0]).z<0:clip=list(reversed(clip))
        for source_pts in source_triangles:
            if any(max(p[k] for p in source_pts)<min(p[k] for p in clip)-1e-5 or min(p[k] for p in source_pts)>max(p[k] for p in clip)+1e-5 for k in (0,1)):continue
            poly=list(source_pts)
            for a,b in zip(clip,clip[1:]+clip[:1]):
                poly=clip_edge(poly,a,b)
                if len(poly)<3:break
            if len(poly)<3:continue
            area=sum((poly[j]-poly[0]).cross(poly[j+1]-poly[0]).length for j in range(1,len(poly)-1))
            if area<1e-7:continue
            j=len(verts);verts.extend(tuple(p+Vector((0,0,3.5))) for p in poly);faces.append(tuple(range(j,j+len(poly))))
    ob=nm(name,verts,faces,m,'bo_hull')
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.002)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0001)
    for _ in range(2):
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.005)
        bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.005)
    tiny=[face for face in bm.faces if face.calc_area()<1e-5]
    if tiny:bmesh.ops.delete(bm,geom=tiny,context='FACES')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    # Separate disconnected face fans at point contacts before thickening.
    # This removes no surface: each face gets a vertex for its local fan.
    top_vertices=[];fan_index={}
    for vertex in bm.verts:
        pending=set(vertex.link_faces)
        while pending:
            seed=pending.pop();fan={seed};stack=[seed]
            while stack:
                face=stack.pop()
                for edge in face.edges:
                    if vertex not in edge.verts:continue
                    for adjacent in edge.link_faces:
                        if adjacent in pending:pending.remove(adjacent);fan.add(adjacent);stack.append(adjacent)
            index=len(top_vertices);top_vertices.append(tuple(vertex.co))
            for face in fan:fan_index[(vertex,face)]=index
    top_faces=[tuple(fan_index[(vertex,face)] for vertex in face.verts) for face in bm.faces]
    bm.free();ob.data.clear_geometry();ob.data.from_pydata(top_vertices,[],top_faces);ob.data.update()
    bm=bmesh.new();bm.from_mesh(ob.data)
    # Extrude the coherent clipped skin inward to seat it in the existing shell.
    geom=bmesh.ops.extrude_face_region(bm,geom=list(bm.faces),use_keep_orig=True)['geom']
    bottom=[v for v in geom if isinstance(v,bmesh.types.BMVert)]
    bmesh.ops.translate(bm,verts=bottom,vec=Vector((0,0,-4)))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();ob.data.update()
    return ob
boundary_cache={}
def boundary(a):
    if a in boundary_cache:return boundary_cache[a]
    c,s=math.cos(a),math.sin(a);last=0
    for r in range(60,2400,10):
        if surf(r*c,-67.5+r*s) is None:break
        last=r
    assert last>200,(a,last)
    lo,hi=last,last+10
    for _ in range(20):
        mid=(lo+hi)/2
        if surf(mid*c,-67.5+mid*s) is None:hi=mid
        else:lo=mid
    boundary_cache[a]=lo-9;return lo-9
for sector in range(20):
    a0=math.tau*sector/20+.010;a1=math.tau*(sector+1)/20-.010
    # Staggered diagonal joints create sweeping shields rather than a square grid.
    for band in range(2):
        inner=[];outer=[];NU=17
        for ui in range(NU):
            u=ui/(NU-1);a=a0+(a1-a0)*u
            split=.46+.10*(u-.5)*(1 if sector%2 else -1)
            lo,hi=(.01,split-.006) if band==0 else (split+.006,.975)
            for line,t in [(inner,lo),(outer,hi)]:
                rr=215+(boundary(a)-215)*t
                line.append((rr*math.cos(a),-67.5+rr*math.sin(a)))
        clipped_armor(f'bo.armor.{sector:02d}.{band}',outer+list(reversed(inner)),P2 if sector%3==0 else P)

# Two continuous tapered spines: contact edges are seated on the original hull.
def ridge(n,y0,y1,w0,w1,height,m,width_factor=1):
    NU,NV=13,161;v=[]
    for j in range(NV):
        t=j/(NV-1);y=y0+(y1-y0)*t;width=((1-t)*w0+t*w1)*width_factor
        for i in range(NU):
            u=-1+2*i/(NU-1);x=u*width
            z=require_top(x,y)+4.2+height*math.sin(math.pi*t)**.5*(1-u*u)
            v.append((x,y,z))
    N=len(v);v += [(x,y,require_top(x,y)-1) for x,y,z in v]
    f=[]
    for j in range(NV-1):
        for i in range(NU-1):
            q=(j*NU+i,j*NU+i+1,(j+1)*NU+i+1,(j+1)*NU+i);f.extend([q,tuple(x+N for x in reversed(q))])
    edge=list(range(NU))+[j*NU+NU-1 for j in range(1,NV)]+list(range(N-2,N-NU-1,-1))+[j*NU for j in range(NV-2,0,-1)]
    f += [(a,b,b+N,a+N) for a,b in zip(edge,edge[1:]+edge[:1])]
    return nm(n,v,f,m,'bo_hull')
ridge('bo.spine.fore',140,805,34,4,15,P)
ridge('bo.spine.aft',-275,-730,38,5,13,P)
ridge('bo.spine.fore.inlay',150,785,3,1,16.5,G)
ridge('bo.spine.aft.inlay',-288,-715,3,1,14.5,G)

# Broad-root swept fins, with integral fairing feet. Eight physical blades only.
for side in [-1,1]:
    for i,(xx,yy,h) in enumerate([(112.5,540,72),(262.5,240,96),(765,-255,105),(982.5,-465,80)]):
        x=side*xx;length=145
        profile=[(-20,yy+70,0),(-28,yy-45,3),(-12,yy-88,0),(0,yy-65,h),(12,yy-88,0),(28,yy-45,3),(20,yy+70,0)]
        fit=1.
        while any(surf(x+dx*fit,yy+(y-yy)*fit) is None for dx,y,dz in profile):
            fit*=.9
            assert fit>.3,('fin cannot fit source hull',side,i)
        profile=[(dx*fit,yy+(y-yy)*fit,dz) for dx,y,dz in profile]
        print('FIN_ROOT_FIT',side,i,fit)
        vv=[(x+dx,y,require_top(x+dx,y)+3+dz) for dx,y,dz in profile]
        vv.append((x,yy+24,require_top(x,yy+24)+5))
        ff=[(7,j,(j+1)%7) for j in range(7)]
        ff.append(tuple(range(6,-1,-1)))
        blade=nm(f'bo.fin.{side}.{i}',vv,ff,P,'bo_hull');blade['role']='swept_blade'

# Propulsion: large flattened duct with a long blended shoulder; no service covers/louvers.
contacts=[]
for side in [-1,1]:
    x=side*360;mod='bo_propulsion';root=empty(f'bo.drive.{side}.root',(x,0,0),mod)
    root['exhaust_axis_world']=[0.,-1.,0.]
    profile=[]
    for y,rx,rz in [(-435,17,8),(-490,51,24),(-570,89,38),(-660,96,43),(-735,91,39),(-795,84,34),(-830,80,31)]:
        b=surf(x,y,False)
        z=(b-17) if b is not None else -74
        profile.append((y,rx,rz,z))
        if b is not None:contacts.append({'side':side,'x':x,'y':y,'hull_bottom_z':b,'shell_top_z':z+rz})
    # Close outer shell into a recessed internal wall, with open aft mouth.
    prof=profile+[(y,rx-9,rz-8,z) for y,rx,rz,z in reversed(profile[2:])]
    N=48;v=[(rx*math.cos(i*math.tau/N),y,z+rz*math.sin(i*math.tau/N)) for y,rx,rz,z in prof for i in range(N)]
    f=[(k*N+i,k*N+(i+1)%N,((k+1)%len(prof))*N+(i+1)%N,((k+1)%len(prof))*N+i) for k in range(len(prof)) for i in range(N)]
    nm(f'bo.drive.{side}.shell',v,f,P,mod,root,True)
    y,rx,rz,z=profile[-1]
    ellipse_ring(f'bo.drive.{side}.lip',0,y,z,rx,rz,rx-9,rz-8,6,G,mod,root)
    ellipse_ring(f'bo.drive.{side}.liner',0,y+8,z,rx-8,rz-7,rx-13,rz-12,12,D,mod,root)
    # Elliptic emissive face lies well inside the throat and is partly occluded by lip.
    N=48;vv=[(0,y+46,z)]+[(64*math.cos(i*math.tau/N),y+46,z+20*math.sin(i*math.tau/N)) for i in range(N)]
    nm(f'bo.drive.{side}.throat',vv,[(0,i+1,(i+1)%N+1) for i in range(N)],C,mod,root)
    root['outlet_width']=160.;root['interface']='hull underside blended contact; retain stern opening'

# Two matching coarse articulated turrets at original mount coordinates.
for i in range(2):
    mod='bo_weapons';loc=anchors[f'weapon.{i}.mount'];root=empty(f'bo.turret.{i}.root',loc,mod)
    cyl(f'bo.turret.{i}.seat',(0,0,0),69,22,D,mod,root,32)
    yaw=empty(f'bo.turret.{i}.yaw',(0,0,14),mod,root);yaw['motion_axis']='Z';yaw['range_deg']=[-70.,70.]
    cyl(f'bo.turret.{i}.collar',(0,0,0),62,12,G,mod,yaw,32)
    for sign in [-1,1]:box(f'bo.turret.{i}.yoke.{sign}',(sign*47,-8,27),(17,72,54),P,mod,yaw,5)
    pitch=empty(f'bo.turret.{i}.pitch',(0,-10,38),mod,yaw);pitch['motion_axis']='X';pitch['range_deg']=[0.,25.]
    box(f'bo.turret.{i}.body',(0,12,1),(83,95,56),P,mod,pitch,10)
    for sign in [-1,1]:
        pin=cyl(f'bo.turret.{i}.bearing.{sign}',(sign*54,-10,38),18,7,G,mod,yaw,24);pin.rotation_euler.y=math.pi/2
        barrel=ydisc(f'bo.turret.{i}.barrel.{sign}',(sign*25,-73,0),23,100,P,mod,pitch,8)
        ellipse_ring(f'bo.turret.{i}.muzzle.{sign}',sign*25,-126,0,23,23,15,15,7,D,mod,pitch)
        ydisc(f'bo.turret.{i}.emitter.{sign}',(sign*25,-123,0),13,2,R,mod,pitch)
    cyl(f'bo.turret.{i}.top_signal',(0,15,31),16,3,R,mod,pitch,32)

# Heavy optical main laser: same anchor, yaw collar and pitch cradle exposed at the stern.
mod='bo_laser';root=empty('bo.laser.root',anchors['laser.mount'],mod)
box('bo.laser.fixed_mount',(0,-63,0),(160,155,36),D,mod,root,12)
yaw=empty('bo.laser.yaw',(0,-133,28),mod,root);yaw['motion_axis']='Z';yaw['range_deg']=[-25.,25.]
cyl('bo.laser.turntable',(0,0,-10),99,19,G,mod,yaw,48)
for sign in [-1,1]:
    box(f'bo.laser.yoke.{sign}',(sign*84,-4,23),(24,117,76),P,mod,yaw,10)
    pin=cyl(f'bo.laser.bearing.{sign}',(sign*98,-5,36),29,9,G,mod,yaw,32);pin.rotation_euler.y=math.pi/2
pitch=empty('bo.laser.pitch',(0,-5,36),mod,yaw);pitch['motion_axis']='X';pitch['range_deg']=[0.,20.]
box('bo.laser.optical_body',(0,-33,0),(142,153,113),P,mod,pitch,18)
ydisc('bo.laser.rear_cell',(0,44,0),48,10,D,mod,pitch,12)
ellipse_ring('bo.laser.front_armor',0,-114,0,70,55,49,40,17,G,mod,pitch)
ellipse_ring('bo.laser.optical_lip',0,-120,0,50,41,37,31,8,D,mod,pitch)
ellipse_ring('bo.laser.focus_ring',0,-116,0,39,32,32,25,3,R,mod,pitch)
ydisc('bo.laser.lens',(0,-108,0),31,3,L,mod,pitch)
ydisc('bo.laser.emitter',(0,-110,0),15,2,R,mod,pitch)

# Layered raised energy core centered on the original circular footprint.
mod='bo_core';root=empty('bo.core.root',(0,-67.5,0),mod)
N=72
prof=[(192,211),(192,218),(178,235),(159,241),(157,230),(182,210)]
v=[]
for r,z in prof:
    for i in range(N):
        x,y=r*math.cos(i*math.tau/N),r*math.sin(i*math.tau/N)
        seated_z=require_top(x,y-67.5)-1 if z<=211 else z
        v.append((x,y,seated_z))
f=[(k*N+i,k*N+(i+1)%N,((k+1)%len(prof))*N+(i+1)%N,((k+1)%len(prof))*N+i) for k in range(len(prof)) for i in range(N)]
nm('bo.core.armored_seat',v,f,P,mod,root)
ring('bo.core.shadow_gap',(0,0,237),172,120,12,D,mod,root,72)
ring('bo.core.emitter_band',(0,0,248),171,157,8,R,mod,root,72)
ring('bo.core.containment',(0,0,256),155,116,12,D,mod,root,72)
ring('bo.core.retaining_lip',(0,0,261),137,115,7,G,mod,root,72)
ring('bo.core.inner_glow',(0,0,264),118,110,4,R,mod,root,72)
# Shallow convex dome: large calm lens, stepped dark restraint below.
v=[(0,0,290)]
for j in range(1,9):
    r=110*j/8;z=264+26*math.sqrt(max(0,1-(r/110)**2))
    v += [(r*math.cos(i*math.tau/N),r*math.sin(i*math.tau/N),z) for i in range(N)]
f=[(0,1+i,1+(i+1)%N) for i in range(N)]
for j in range(7):
    a=1+j*N;b=a+N
    f += [(a+i,b+i,b+(i+1)%N,a+(i+1)%N) for i in range(N)]
f.append(tuple(reversed(range(1+7*N,1+8*N))))
nm('bo.core.energy_dome',v,f,L,mod,root,True)
cyl('bo.core.nucleus',(0,0,288.5),18,3,R,mod,root,48)
for j in range(8):
    a=j*math.tau/8
    # Broad retaining ribs, coarse segmentation only; actual emitter clearance remains a B4 task.
    o=box(f'bo.core.retainer.{j}',(174*math.cos(a),174*math.sin(a),239),(39,17,22),G,mod,root,3)
    o.rotation_euler.z=a
empty('bo.core.ring_origin',(0,0,255),mod,root)['purpose']='future ring-barrage origin; no gameplay instantiated'

views=[('stern',(1850,-2600,1350),(0,-80,30),3200),('bow',(1800,2450,1300),(0,0,45),3200),('top',(0,-60,3400),(0,-60,0),3000),('side',(2300,-900,240),(0,-140,20),2800),('core',(540,-650,740),(0,-67.5,245),700),('propulsion',(930,-1200,-460),(360,-650,-80),700),('weapons',(600,-1270,480),(0,-730,80),690),('portal',(430,-1260,230),(180,-817,-6),650)]
for name,loc,target,ortho in views:camera('BO_'+name,loc,target,ortho)
bpy.context.view_layer.update()
scene=bpy.context.scene;scene.camera=bpy.data.objects['BO_stern']
manifest=[];tri=0;deps=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    row={'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module'),'type':o.type,'parent':o.parent.name if o.parent else None,'protected':o.name in contract['protected_source_objects']}
    if o.type=='MESH':
        pts=[o.matrix_world@Vector(c) for c in o.bound_box];row['bounds_world']=[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
        e=o.evaluated_get(deps);m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles);e.to_mesh_clear()
    manifest.append(row)
(RUN/'data/scene_manifest.json').write_text(json.dumps({'objects':manifest,'contract':'data/task_contract.json'},indent=2))
(RUN/'data/contacts.json').write_text(json.dumps(contacts,indent=2))
saved=time.monotonic();save(RUN/'workfiles/blockout_surface_v2.blend')
stats={'objects':len(bpy.data.objects),'new_objects':len([o for o in bpy.data.objects if o.name.startswith('bo.')]),'triangles':tri,'build_seconds':time.monotonic()-start,'save_seconds':time.monotonic()-saved,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(RUN/'data/build_stats.json').write_text(json.dumps(stats,indent=2))
state=json.loads((RUN/'data/state.json').read_text());state.update(status='surface_method_v2_built',method_stage='M3',candidate={'path':'workfiles/blockout_surface_v2.blend','sha256':hashlib.sha256((RUN/'workfiles/blockout_surface_v2.blend').read_bytes()).hexdigest()},surface_method_attempt_count=state.get('surface_method_attempt_count',0)+1,next_action='save/reopen check and actual multi-view review; C independent review')
(RUN/'data/state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
print('BLOCKOUT_BUILT',json.dumps(stats))
