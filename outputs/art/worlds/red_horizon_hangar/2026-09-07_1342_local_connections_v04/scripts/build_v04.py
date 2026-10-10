import bpy,bmesh,math,hashlib,json,ast
from pathlib import Path
from mathutils import Vector,Matrix
BATCH=Path(__file__).resolve().parents[1];ROOT=BATCH.parent
SOURCE=ROOT/'2026-09-07_1217_door_stair_refinement_v03/models/Red_Horizon_ARES07_Aircraft_v03.blend'
DEST=BATCH/'models/Red_Horizon_ARES07_Aircraft_v04.blend'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene;A=bpy.data.collections['Aircraft'];P=bpy.data.collections['Props']
sourcehash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
oldnames=set(bpy.data.objects.keys());modified=set();removed=[]
def fingerprint(o):
 d=[o.type,[list(r) for r in o.matrix_world],o.hide_render]
 if o.type=='MESH':d += [[list(v.co) for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons]]
 if o.type=='CURVE':d += [[[list(p.co)+list(p.handle_left)+list(p.handle_right) for p in sp.bezier_points] for sp in o.data.splines],o.data.bevel_depth]
 if o.type=='CAMERA':d += [o.data.lens,o.data.ortho_scale]
 if o.type=='LIGHT':d += [o.data.energy,list(o.data.color)]
 if hasattr(o.data,'materials'):d += [[m.name for m in o.data.materials]]
 return hashlib.sha256(json.dumps(d).encode()).hexdigest()
before={o.name:fingerprint(o) for o in s.objects}
metal=bpy.data.materials['Aircraft | load-bearing gunmetal'];edge=bpy.data.materials['Aircraft | worn machined rims'];black=bpy.data.materials['Aircraft | rubber seals and recesses'];red=bpy.data.materials['Aircraft | secondary burnt umber armor'];yellow=bpy.data.materials['Markings | faded safety ochre'];gray=bpy.data.materials['Metal | aged graphite'];white=bpy.data.materials['Markings | aged ivory']
F=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
def mesh(n,v,f,mat=metal,col=A,bevel=.008):
 me=bpy.data.meshes.new(n+'_v04');me.from_pydata(v,[],f);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.materials.append(mat)
 o=bpy.data.objects.get(n)
 if o:
  modified.add(n);o.data=me;o.matrix_world=Matrix.Identity(4)
  for m in list(o.modifiers):o.modifiers.remove(m)
 else:o=bpy.data.objects.new(n,me);col.objects.link(o)
 if bevel:m=o.modifiers.new('Fitted edge bevel','BEVEL');m.width=bevel;m.segments=2
 return o
def box(n,loc,dims,mat=metal,col=A,bevel=.008):
 x,y,z=[v/2 for v in dims];o=mesh(n,[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)],F,mat,col,bevel);o.location=loc;return o
def beam(n,a,b,w=.06,mat=metal,col=A):
 a,b=Vector(a),Vector(b);o=box(n,(a+b)/2,(w,w,(b-a).length),mat,col,min(.008,w*.12));o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def cyl(n,loc,r,length,mat=edge,axis=(1,0,0),col=A):
 N=12;v=[(r*math.cos(i*math.tau/N),r*math.sin(i*math.tau/N),z) for z in [-length/2,length/2] for i in range(N)];f=[tuple(range(N-1,-1,-1)),tuple(range(N,N*2))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
 o=mesh(n,v,f,mat,col,.004);o.location=loc;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();return o
def shift(o,z):o.location.z+=z;modified.add(o.name)
def worldverts(o):return [o.matrix_world@v.co for v in o.data.vertices]
def project_z(names,x,y,start=6):
 zs=[]
 for name in names:
  o=bpy.data.objects[name];inv=o.matrix_world.inverted();origin=inv@Vector((x,y,start));direction=(inv.to_3x3()@Vector((0,0,-1))).normalized();hit,p,_,_=o.ray_cast(origin,direction)
  if hit:zs.append((o.matrix_world@p).z)
 return max(zs) if zs else None
# Intake: retain original outer dimensions; replace solid slab by a frame with a
# structural wing-through slot. Vanes / backing stop at the slot, not inside wing.
for side,label,suf in [(-1,'Port',''),(1,'Starboard','.001')]:
 cx=side*2.15;code='Aircraft_'+label
 verts=[];faces=[]
 def block(loc,dims):
  x,y,z=loc;dx,dy,dz=[a/2 for a in dims];j=len(verts);verts.extend([(x-dx,y-dy,z-dz),(x-dx,y-dy,z+dz),(x-dx,y+dy,z-dz),(x-dx,y+dy,z+dz),(x+dx,y-dy,z-dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z-dz),(x+dx,y+dy,z+dz)]);faces.extend([tuple(j+k for k in f) for f in F])
 for z in [1.65,2.71]:block((cx,-.67,z),(1.42,.36,.14))
 block((cx+side*.65,-.67,2.18),(.12,.36,.92))
 for lo,hi in [(1.72,1.985),(2.335,2.64)]:block((cx-side*.65,-.67,(lo+hi)/2),(.12,.36,hi-lo))
 # One watertight C-shaped frame, not touching box shells that confuse booleans.
  # (Indentation below stays inside the mirrored assembly loop.)
 poly=[(2.86,1.58),(1.44,1.58),(1.44,1.985),(1.56,1.985),(1.56,1.72),(2.74,1.72),(2.74,2.64),(1.56,2.64),(1.56,2.335),(1.44,2.335),(1.44,2.78),(2.86,2.78)]
 N=len(poly);verts=[(side*x,y,z) for y in [-.85,-.49] for x,z in poly]
 faces=[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
 mesh('Aircraft_IntakeSurround'+suf,verts,faces,metal,bevel=.012)
 # Keep the dark backing as one editable part with an explicit opening.
 verts=[];faces=[]
 for lo,hi in [(1.74,1.985),(2.335,2.62)]:block((cx,-.862,(lo+hi)/2),(1.18,.054,hi-lo))
 mesh('Aircraft_IntakeDark'+suf,verts,faces,black,bevel=.002)
 for j in range(6):
  idx=j+(0 if side<0 else 6);n='Aircraft_IntakeVane'+('' if idx==0 else f'.{idx:03d}');o=bpy.data.objects[n];x=o.location.x
  verts=[];faces=[]
  for lo,hi in [(1.775,1.965),(2.355,2.585)]:block((x,-.912,(lo+hi)/2),(.054,.035,hi-lo))
  mesh(n,verts,faces,edge,bevel=.004)
 # Front lips and side brackets explain the spar aperture and secure the vanes.
 for z in [1.971,2.349]:box(code+'_IntakeSparSeat_'+str(z),(cx,-.914,z),(1.18,.09,.028),metal,bevel=.004)
 for z in [1.77,2.59]:box(code+'_VaneAnchorRail_'+str(z),(cx,-.895,z),(1.18,.045,.03),metal,bevel=.003)
 for z in [1.88,2.45]:
  box(code+'_IntakeSlotCleat_'+str(z),(cx-side*.65,-.85,z),(.16,.1,.16),metal)
  cyl(code+'_IntakeSlotBolt_'+str(z),(cx-side*.65,-.91,z),.035,.035,edge,(0,1,0))
 # Fairing retains the plan outline, but every lower vertex lands on a real
 # fuselage/wing/pod surface. Explicit triangles avoid non-planar n-gon artifacts.
 n=code+'_WingRootFairing';o=bpy.data.objects[n];top=worldverts(o)[:5];supportnames=['Aircraft_Main','Aircraft_'+label+'_SweptWing','Aircraft_EngineArmor'+suf]
 bot=[]
 for p in top:
  z=project_z(supportnames,p.x,p.y)
  assert z is not None,(n,list(p))
  bot.append((p.x,p.y,z+.002));p.z=max(p.z,z+.045)
 center=sum(top,Vector())/5;bc=sum((Vector(p) for p in bot),Vector())/5
 vs=[tuple(p) for p in top]+bot+[tuple(center),tuple(bc)]
 fs=[(10,i,(i+1)%5) for i in range(5)]+[(11,5+(i+1)%5,5+i) for i in range(5)]+[(i,5+i,5+(i+1)%5,(i+1)%5) for i in range(5)]
 mesh(n,vs,fs,red,bevel=.006)
 # Continuous profiled straps, rather than three overlapping rectangular beams.
 for j,y in enumerate([.38,1.91]):
  profile=[(-.745,2.56),(-.745,2.671),(-.549,2.843),(.549,2.843),(.745,2.671),(.745,2.56)]
  outer=[(x+( -.036 if x<-.6 else .036 if x>.6 else 0),z+.036) for x,z in profile]
  poly=profile+outer[::-1];N=len(poly);vs=[(cx+x,yy,z) for yy in [y-.0425,y+.0425] for x,z in poly]
  fs=[tuple(range(N-1,-1,-1)),tuple(range(N,N*2))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
  mesh(code+f'_PodSaddle_{j}',vs,fs,metal,bevel=.003)
  for k,x in enumerate([cx-.55,cx+.55]):
   box(code+f'_SaddleGasket_{j}_{k}',(x,y,2.836),(.16,.087,.012),black,bevel=.002)
  for k,x in enumerate([cx-.755,cx+.755]):box(code+f'_SaddleFoot_{j}_{k}',(x,y,2.565),(.1,.17,.12),metal)
 for o in list(A.objects):
  if o.name.startswith(code+'_SaddleBolt'):o.location.z=2.889;modified.add(o.name)
 # Tail fin stays at its original angle; a fitted root shoe bridges the engine
 # cylinder and rear fuselage instead of moving the fin.
 for j,y in enumerate([3.25,4.15,4.78]):
  beam(code+f'_TailRootBridge_{j}',(side*1.0,y,2.29),(side*1.67,y,2.40),.16)
  box(code+f'_TailRootSeat_{j}',(side*1.40,y,2.48),(.33,.28,.24),metal)
 box(code+'_TailRootSill',(side*1.4,3.98,2.57),(.25,1.97,.075),metal)
 # Underwing racks have actual hangers at each end.
 for j,y in enumerate([.8,2.1]):box(code+f'_WeaponRailHanger_{j}',(side*4.1,y,1.953),(.2,.16,.13),metal)
# Seat small wing trims / service panels on their existing surface; consistent pairs.
for o in list(A.objects):
 if o.name.startswith('Aircraft_WingLeadingWear'):shift(o,-.014)
 if o.name.startswith('Aircraft_WingServicePanel'):shift(o,-.019)
 if o.name.startswith('Aircraft_WingSerial'):shift(o,-.035)
 if '_FlapHingeTab_' in o.name:shift(o,-.005)
# Clip wing trim footprints outside the engine cover, preserving the wing itself.
for suffix,side in [('',-1),('.001',1)]:
 for base in ['Aircraft_WingServicePanel','Aircraft_WingLeadingWear']:
  o=bpy.data.objects[base+suffix];v=worldverts(o);lo=min(p.z for p in v);hi=max(p.z for p in v);poly=[(abs(p.x),p.y) for p in v[:4]]
  result=[]
  for a,b in zip(poly,poly[1:]+poly[:1]):
   ina=a[0]>=2.95;inb=b[0]>=2.95
   if ina:result.append(a)
   if ina!=inb:
    t=(2.95-a[0])/(b[0]-a[0]);result.append((2.95,a[1]+t*(b[1]-a[1])))
  N=len(result);vs=[(side*x,y,z) for z in [lo,hi] for x,y in result]
  fs=[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]+[(j,(j+1)%N,(j+1)%N+N,j+N) for j in range(N)]
  mesh(o.name,vs,fs,o.data.materials[0],bevel=.003)
# Clearance cuts: the existing wing is the immutable cutting reference. Trim the
# intake's hidden rear corner, then recess the fairing away from the frame.
def clearance_cut(target,reference,margin):
 bpy.context.view_layer.update();o=bpy.data.objects[target];ref=bpy.data.objects[reference];dg=bpy.context.evaluated_depsgraph_get()
 me=bpy.data.meshes.new_from_object(ref.evaluated_get(dg));bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();c=bpy.data.objects.new('TemporaryClearanceCutter',me);s.collection.objects.link(c);c.matrix_world=ref.matrix_world.copy()
 d=c.modifiers.new('Assembly allowance','DISPLACE');d.direction='NORMAL';d.strength=margin;d.mid_level=0
 bpy.context.view_layer.update();m=o.modifiers.new('Machined assembly recess','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=c
 bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True);modified.add(target)
for label,suffix in [('Port',''),('Starboard','.001')]:
 clearance_cut('Aircraft_IntakeSurround'+suffix,'Aircraft_'+label+'_SweptWing',.012)
 clearance_cut('Aircraft_'+label+'_WingRootFairing','Aircraft_IntakeSurround'+suffix,.014)
# Share the final fitted shape through an exact geometric reflection; this removes
# a 22 mm triangulation difference between the two old shoulder surfaces.
a=bpy.data.objects['Aircraft_Port_WingRootFairing'];b=bpy.data.objects['Aircraft_Starboard_WingRootFairing'];b.data=a.data.copy()
for v in b.data.vertices:v.co.x=-v.co.x
bm=bmesh.new();bm.from_mesh(b.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(b.data);bm.free();modified.add(b.name)
# Re-seat the existing nose cap and side rescue markings on actual fuselage faces.
o=bpy.data.objects['Aircraft_NoseDorsalAccess'];vv=worldverts(o)
for j,p in enumerate(vv):p.z=project_z(['Aircraft_Main'],p.x,p.y)+(.002 if j<4 else .027)
mesh(o.name,[tuple(p) for p in vv],[list(f.vertices) for f in o.data.polygons],o.data.materials[0],bevel=.002)
shift(bpy.data.objects['Aircraft_NoseAccessRearSeam'],-.017)
for side,suffix in [(-1,''),(1,'.001')]:
 o=bpy.data.objects['Aircraft_RescueStripe'+suffix];pts=[];body=bpy.data.objects['Aircraft_Main']
 for y,z in [(-3.15,2.43),(-2.45,2.43),(-2.45,2.50),(-3.15,2.50)]:
  hit,p,_,_=body.ray_cast(Vector((side*5,y,z)),Vector((-side,0,0)));assert hit;p.x+=side*.002;pts.append(p)
 vs=[tuple(p) for p in pts]+[tuple(p+Vector((side*.009,0,0))) for p in pts]
 mesh(o.name,vs,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],yellow,bevel=.002)
for x in [-.18,.18]:box('Aircraft_Cockpit_SeatRunner_'+str(x),(x,-1.62,2.3575),(.095,.57,.085),metal)
# Dorsal access housing conforms to the sloped central roof. Existing louvers are
# retained as a raised service cassette supported by gasket and perimeter curb.
o=bpy.data.objects['Aircraft_DorsalAccessPlate'];vs=worldverts(o)
for p in vs:
 if p.z<2.9:p.z=project_z(['Aircraft_Main'],p.x,p.y)+.002
mesh(o.name,[tuple(p) for p in vs],F,metal,bevel=.01)
for x in [-.59,.59]:box('Aircraft_DorsalLouver_Curb_'+str(x),(x,1.55,2.967),(.09,2.62,.038),metal)
for y in [.32,2.77]:cyl('Aircraft_DorsalHinge_'+str(y),(-.705,y,2.92),.045,.23,edge,(0,1,0))
# Gear: reconstruct paired torque links with unique names, joined to real clevises.
for label,x,y in [('Nose',0,-4.3),('Port',-2.15,2.7),('Starboard',2.15,2.7)]:
 code='Aircraft_'+label
 for n in [code+'_TorqueLinkLower',code+'_TorqueLinkUpper']:
  removed.append(n);bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
 for side,lr in [(-1,'L'),(1,'R')]:
  sx=x+side*.16
  beam(code+'_TorqueLinkLower_'+lr,(sx,y,.70),(sx,y-.21,.96),.07)
  beam(code+'_TorqueLinkUpper_'+lr,(sx,y-.21,.96),(sx,y+.12,1.22),.07)
 for zz,yy in [(.70,y),(1.22,y+.12)]:cyl(code+'_TorqueClevis_'+str(zz),(x,yy,zz),.065,.39,metal)
 # The original piston ended above the axle; use an enclosed fork/knuckle.
 box(code+'_AxleFork',(x,y,.535),(.19,.22,.30),metal)
 # Wheel chocks are tangent to the actual tire in side elevation. At h=.22,
 # tangent normal n=(0,+/-.866,-.5); minimum ground point stays Z=0.
 for front in [True,False]:
  idx={'Nose':0,'Port':2,'Starboard':4}[label]+(0 if front else 1);n='Aircraft_WheelChock'+('' if idx==0 else f'.{idx:03d}')
  sign=-1 if front else 1;h=.22
  bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();tv=[]
  for t in A.objects:
   if t.name.startswith(code+'_Tyre'):
    ev=t.evaluated_get(dg);me=ev.to_mesh();tv.extend(ev.matrix_world@v.co for v in me.vertices);ev.to_mesh_clear()
  tangent=max(.8660254*sign*(p.y-y)-.5*p.z for p in tv)+.0006
  d0=tangent/.8660254;d1=(tangent+.5*h)/.8660254
  poly=[(y+sign*d0,0),(y+sign*(d1+.19),0),(y+sign*(d1+.19),h),(y+sign*d1,h)]
  vv=[(xx,yy,z) for xx in [x-.425,x+.425] for yy,z in poly];ff=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
  mesh(n,vv,ff,yellow,bevel=.003)
# Three wall-side service cabinets: unchanged x/y and envelope, bottom recessed
# by 60 mm into the original body and supported by feet at ground level.
for i in range(3):
 n='West_ServiceManifold'+('' if i==0 else f'.{i:03d}');o=bpy.data.objects[n];modified.add(n);o.data=o.data.copy()
 for v in o.data.vertices:
  p=o.matrix_world@v.co
  if p.z<.1:p.z=.06;v.co=o.matrix_world.inverted()@p
 cx,cy=o.location.x,o.location.y;front=cx+.8;tag=f'ServiceCabinet_{i+1:02d}'
 # Panels are on +X (aisle-facing), preserving original wall clearance.
 for yy in [cy-.93,cy+.93]:
  for xx in [cx-.61,cx+.61]:box(tag+f'_Foot_{xx}_{yy}',(xx,yy,.05),(.27,.24,.1),black,P)
 for yy in [cy-1.09,cy+1.09]:box(tag+'_Corner_'+str(yy),(front+.012,yy,1.15),(.045,.08,2.12),edge,P)
 box(tag+'_LidSeam',(front+.005,cy,2.01),(.02,2.11,.022),black,P,bevel=.002)
 box(tag+'_LidLip',(front+.019,cy,2.05),(.035,2.11,.035),edge,P)
 for j,yy in enumerate([cy-.72,cy+.72]):
  box(tag+f'_LatchSeat_{j}',(front+.028,yy,1.97),(.065,.16,.30),metal,P)
  box(tag+f'_Latch_{j}',(front+.076,yy,1.98),(.055,.085,.18),edge,P)
  cyl(tag+f'_Hinge_{j}',(cx-.805,yy,2.02),.047,.26,edge,(0,1,0),P)
 # Continue lid seams and corner angles onto both sides, with carrying handles.
 for sign in [-1,1]:
  yy=cy+sign*1.15
  box(tag+'_SideLidSeam_'+str(sign),(cx,yy,2.01),(1.51,.018,.022),black,P,bevel=.002)
  box(tag+'_CornerReturn_'+str(sign),(front-.045,yy,1.15),(.12,.04,2.12),edge,P)
  for xx in [cx-.24,cx+.24]:beam(tag+f'_SideHandleMount_{sign}_{xx}',(xx,yy,1.36),(xx,yy+sign*.09,1.36),.045,edge,P)
  beam(tag+'_SideCarryHandle_'+str(sign),(cx-.24,yy+sign*.09,1.36),(cx+.24,yy+sign*.09,1.36),.045,edge,P)
 # recessed handle, protection pocket and a functional lower service panel
 box(tag+'_HandlePocket',(front+.011,cy,1.56),(.024,.57,.23),black,P)
 for yy in [cy-.23,cy+.23]:beam(tag+'_HandleMount_'+str(yy),(front+.02,yy,1.56),(front+.105,yy,1.56),.047,edge,P)
 beam(tag+'_CarryHandle',(front+.105,cy-.23,1.56),(front+.105,cy+.23,1.56),.045,edge,P)
 box(tag+'_ServicePanel',(front+.022,cy,.86),(.045,1.68,.83),metal,P)
 for j in range(4+i):box(tag+f'_Vent_{j}',(front+.049,cy-.56+j*(1.12/(3+i)),.79 if i!=1 else .98),(.012,.065,.39 if i!=1 else .19),black,P,bevel=.002)
 # Broad toe rail and two patches of exposed edge wear, not a texture overhaul.
 box(tag+'_ToeGuard',(front+.023,cy,.16),(.055,2.02,.13),metal,P)
 for yy in [cy-.84,cy+.68]:box(tag+'_EdgeWear_'+str(yy),(front+.044,yy,2.073),(.008,.17,.013),edge,P,bevel=.001)
 for j in range(i+1):box(tag+f'_Warning_{j}',(front+.049,cy-.48+j*.17,1.23),(.012,.09,.12),yellow,P,bevel=.002)
 text=bpy.data.curves.new(tag+'_ID','FONT');text.body=['PWR / 01','COOL / 02','HYD / 03'][i];text.size=.16;text.align_x='CENTER';ob=bpy.data.objects.new(tag+'_ID',text);P.objects.link(ob);text.materials.append(white);ob.location=(front+.052,cy,1.78);ob.rotation_euler=(math.pi/2,0,math.pi/2)
# Add review cameras only. All original cameras and light settings remain unchanged.
jobs=[('01_IntakeSide',(-4.7,-2.2,3.7),(-1.95,-.3,2.53),43),('02_RearConnections',(0,10.6,3.25),(0,2.5,2.75),40),('03_LandingGear',(-3.9,5.9,1.05),(-2.15,2.8,.80),38),('04_ServiceCabinets',(-5.5,-9,3.1),(-14.45,-7.35,1.1),27),('05_IntakeFront',(-4.9,-6,2.5),(-2.13,-.5,2.14),55)]
for key,loc,target,lens in jobs:
 d=bpy.data.cameras.new('Camera_v04_'+key);o=bpy.data.objects.new(d.name,d);bpy.data.collections['Cameras'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
bpy.context.view_layer.update()
protected=[n for n in before if n not in modified and n not in removed]
violations=[n for n in protected if fingerprint(bpy.data.objects[n])!=before[n]];assert not violations,violations
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==sourcehash
report=dict(source=str(SOURCE),source_sha256=sourcehash,output=str(DEST),modified=sorted(modified),removed=removed,created=sorted(set(bpy.data.objects.keys())-oldnames),protected_count=len(protected),protected_violations=violations,jobs=jobs)
(BATCH/'data/change_manifest.json').write_text(json.dumps(report,indent=2))
s['Revision_v04']='Local mount, intake slot, paired torque links, grounded chocks and service cabinet detailing.'
s.frame_set(1);s.camera=bpy.data.objects['Camera_01_Player_175cm'];s.render.filepath=str(BATCH/'renders/final/01_IntakeSide_v04.png')
t=bpy.data.texts.new('build_v04.py');t.write(Path(__file__).read_text());bpy.ops.wm.save_as_mainfile(filepath=str(DEST));print('V04_SAVED',len(modified),len(report['created']),flush=True)
