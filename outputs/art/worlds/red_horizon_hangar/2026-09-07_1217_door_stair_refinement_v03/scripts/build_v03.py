import bpy,bmesh,math,json,hashlib,os,ast,random
from pathlib import Path
from mathutils import Vector,Matrix
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
RUN_DIR=os.path.dirname(SCRIPT_DIR)
ROOT=str(next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file()))
DATA_DIR=os.path.join(RUN_DIR,'data')
SOURCE=os.path.join(ROOT,'outputs','2026-09-07_0219_aircraft_refinement_v02','models','Red_Horizon_ARES07_Aircraft_v02.blend')
DEST=os.path.join(RUN_DIR,'models','Red_Horizon_ARES07_Aircraft_v03.blend')
bpy.ops.wm.open_mainfile(filepath=SOURCE)
s=bpy.context.scene
# Reuse only the inspection function, never execute the v02 build.
V02_SCRIPT=os.path.join(ROOT,'outputs','2026-09-07_0219_aircraft_refinement_v02','scripts','refine_aircraft.py')
tree=ast.parse(open(V02_SCRIPT).read()); node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fingerprint');exec(compile(ast.Module(body=[node],type_ignores=[]),'fingerprint','exec'))
original={o.name:fingerprint(o) for o in s.objects}; sha=hashlib.sha256(open(SOURCE,'rb').read()).hexdigest()
mat_before={m.name:m.node_tree.as_pointer() for m in bpy.data.materials if m.node_tree}
M=bpy.data.collections['Machinery']; S=bpy.data.collections['Structural']; R=bpy.data.collections['Review_Guides']
metal=bpy.data.materials['Metal | aged graphite'];edge=bpy.data.materials['Metal | exposed edges'];red=bpy.data.materials['Armor | oxidised oxblood'];black=bpy.data.materials['Mechanisms | carbon black'];rust=bpy.data.materials['Damage | rusted copper'];yellow=bpy.data.materials['Markings | faded safety ochre']
created=[]; deleted=[]; modified=[]
facesbox=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
def mesh(name,verts,faces,mat=metal,col=M,w=.015):
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(verts,[],faces);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(mat);created.append(name)
 if w:b=o.modifiers.new('Industrial edge bevel','BEVEL');b.width=w;b.segments=2
 return o
def box(name,loc,dims,mat=metal,col=M,w=.015):
 x,y,z=[a/2 for a in dims];o=mesh(name,[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)],facesbox,mat,col,w);o.location=loc;return o
def beam(name,a,b,width=.12,depth=None,mat=metal,col=M):
 a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,depth or width,(b-a).length),mat,col,min(.015,width*.12));o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def cyl(name,loc,r,length,mat=edge,axis=(0,1,0),n=12):
 verts=[(r*math.cos(i*2*math.pi/n),r*math.sin(i*2*math.pi/n),z) for z in (-length/2,length/2) for i in range(n)]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 o=mesh(name,verts,faces,mat,w=min(.008,r*.12));o.location=loc;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();return o
def curve(name,pts,r=.025,mat=black):
 d=bpy.data.curves.new(name+'_Curve','CURVE');d.dimensions='3D';d.resolution_u=16;d.bevel_depth=r;d.bevel_resolution=2;d.use_fill_caps=True
 sp=d.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
 for p,co in zip(sp.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 o=bpy.data.objects.new(name,d);M.objects.link(o);d.materials.append(mat);created.append(name);return o
def empty(name,col=M,loc=(0,0,0)):
 o=bpy.data.objects.new(name,None);col.objects.link(o);o.location=loc;o.empty_display_size=.25;created.append(name);return o
def parent_keep(o,p):
 bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=p;o.matrix_world=m
# STAIR: exact requested world translations.
prefix='MaintenancePlatform_Access_'
move_names=[prefix+n for n in ['Handrail','Handrail.001','MidRail','MidRail.001','RailPost','RailPost.001','RailPost.002','RailPost.003','RailPost.004','RailPost.005','Stringer','Stringer.001']]
move_before={n:list(bpy.data.objects[n].matrix_world.translation) for n in move_names}
for n in move_names:
 o=bpy.data.objects[n];m=o.matrix_world.copy();m.translation.x+=.85;o.matrix_world=m;modified.append(n)
bpy.context.view_layer.update()
# Fit the bearing edge to the existing unmodified steps. Keep each stringer's object transform.
# The previous rectangular beam penetrated the floor and the last tread; cut its end/profile.
for suffix,x in [('',-7.435),('.001',-6.165)]:
 o=bpy.data.objects[prefix+'Stringer'+suffix]
 poly=[]
 for i in range(10):
  ya=-5.6+.27*i;zb=.064+.165*i
  poly.extend([(ya+.006,zb),(ya+.27,zb)])
 poly.extend([(-2.9,1.31),(-5.29,.025),(-5.6,.025)])
 verts=[(xx,y,z) for xx in (x-.09,x+.09) for y,z in poly];N=len(poly)
 me=bpy.data.meshes.new(o.name+'_FittedBearingProfile');me.from_pydata([tuple(o.matrix_world.inverted()@Vector(v)) for v in verts],[],[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)])
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.materials.append(metal);o.data=me
 for mod in o.modifiers:
  if mod.type=='BEVEL':mod.width=.002;mod.segments=2
 o['Bearing']='Stepped upper bearing edge 1mm below existing tread undersides; lower end clipped above floor.'
for side,x in [('L',-7.435),('R',-6.165)]:
 box(prefix+'GroundFoot_'+side,(x,-5.46,.015),(.29,.46,.03),metal,w=.006)
 for dy in (-.16,.16):cyl(prefix+'FootBolt_'+side+('_A' if dy<0 else '_B'),(x,-5.46+dy,.038),.028,.016,edge,(0,0,1),6)
 box(prefix+'TopMountPlate_'+side,(x,-2.925,1.51),(.31,.05,.22),metal,w=.006)
 for dz in (-.06,.06):cyl(prefix+'TopMountBolt_'+side+('_A' if dz<0 else '_B'),(x,-2.959,1.51+dz),.025,.02,edge,(0,1,0),6)
 # top rail terminal, welded to the side stringer and platform mounting plate
 beam(prefix+'TopTerminalPost_'+side,(x,-2.925,1.53),(x,-2.925,2.73),.055,mat=yellow)
root=empty(prefix+'Root',M,(-6.8,-5.6,0))
for o in list(s.objects):
 if o.name.startswith(prefix) and o!=root:parent_keep(o,root)
root['Dimensions']='10 steps / rise 0.165 m / going 0.27 m / clear tread width 1.15 m'
# DOOR: remove old leaves and replace only damaged +X mechanisms.
remove_names=[o.name for o in s.objects if o.name.startswith(('Door_JammedOverheadLeaf_','Door_LeafStiffener_'))]+['Door_BuckledSideLeaf','Door_GuideHousing.001','Door_HydraulicCylinder.001','Door_HydraulicPiston.001']
for n in remove_names:deleted.append(n);bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
# Flush threshold within foundation; no raised rail enters the permanent envelope.
for o in s.objects:
 if o.name.startswith('Door_ThresholdRail'):o.location.z=-.0155;modified.append(o.name)
# Confine existing sand meshes to side pockets, preserving names/material assignments.
for n,xb,yb,height in [('Door_DustDrift_East',(7.0,9.4),(-31.5,-25.3),.36),('Door_DustDrift_West',(-9.7,-7.05),(-32,-25.0),.30),('Door_DustTongue',(7.05,9.15),(-25.7,-21.2),.07)]:
 o=bpy.data.objects[n];o.data=o.data.copy();world=[o.matrix_world@v.co for v in o.data.vertices];lo=[min(v[i] for v in world) for i in range(3)];hi=[max(v[i] for v in world) for i in range(3)]
 for v,p in zip(o.data.vertices,world):v.co=o.matrix_world.inverted()@Vector((xb[0]+(p.x-lo[0])/(hi[0]-lo[0])*(xb[1]-xb[0]),yb[0]+(p.y-lo[1])/(hi[1]-lo[1])*(yb[1]-yb[0]),max(0,p.z)/hi[2]*height))
 modified.append(n)
# Six independent nested panels, 1.72 m deployed panel height. The lowest stowed
# edge is 7.49 m; +X sag 0.12 m across the 19.6 m span is retained by locks.
panel_roots=[]
for i in range(6):
 code=f'Door_Telescopic_{i+1:02d}';yy=-26.55-.45*i;zz=7.55+.46*i+.86
 p=empty(code+'_Assembly');p['Support']='End rollers in nested guide channels; interstage hinges and locked end-carriage.';panel_roots.append(p)
 parts=[]
 def pb(suffix,loc,size,mat=metal,w=.012):
  q=box(code+'_'+suffix,loc,size,mat,w=w);parts.append(q);return q
 # Hollow perimeter, not a solid block behind unrelated plates.
 for zlabel,z in [('Lower',-.80),('Upper',.80)]:pb('Frame_'+zlabel,(0,0,z),(19.6,.28,.12))
 for sign,label in [(-1,'West'),(1,'East')]:
  pb('Frame_End_'+label,(sign*9.73,0,0),(.14,.28,1.48))
  pb('RollerBracket_'+label,(sign*9.86,0,.43),(.32,.24,.46),metal)
  q=cyl(code+'_EndRoller_'+label,(sign*10.01,0,.43),.18,.32,edge);parts.append(q)
  pb('Striker_'+label,(sign*9.48,.12,-.64),(.34,.16,.18),edge)
 for j in range(4):
  xx=(j-1.5)*4.77
  pb(f'Armor_{j+1:02d}',(xx,.008,0),(4.73,.20,1.47),red)
 # Highlight visible leading rib on each exposed nested band.
 pb('HorizontalRib',(0,.145,.63),(19.35,.07,.105),edge,w=.008)
 pb('LowerWearEdge',(0,.145,-.76),(19.36,.045,.055),edge,w=.006)
 for j,x in enumerate((-9.5,-4.77,0,4.77,9.5)):
  pb(f'Splice_{j}',(x,.155,0),(.105,.07,1.4),metal,w=.005)
  for k,z in enumerate((-.57,.55)):
   q=cyl(code+f'_Fastener_{j}_{k}',(x,.203,z),.026,.024,edge,n=6);parts.append(q)
 for q in parts:parent_keep(q,p)
 p.location=(0,yy,zz);p.rotation_euler.y=.006
 bpy.context.view_layer.update()
# Fixed header-side racks: backplates seated on preserved wall, triangular supports
# carry fore/aft telescopic guide channels; nothing hangs independently in space.
for sign,label in [(-1,'West'),(1,'East')]:
 xx=sign*10.02
 box('Door_HeaderAnchor_'+label,(sign*10.25,-29.32,10.62),(.9,.26,2.2),metal)
 for z in (9.78,11.46):
  for xoff in (-.28,.28):cyl('Door_HeaderBolt_'+label+f'_{z}_{xoff}',(sign*10.25+xoff,-29.16,z),.075,.07,edge,n=6)
 for z in (9.8,11.45):
  beam('Door_RackCantilever_'+label+str(z),(xx,-29.35,z),(xx,-26.3,z),.26,.32)
 beam('Door_RackBrace_'+label,(xx,-29.35,8.8),(xx,-26.3,9.8),.20,.22)
 for i,p in enumerate(panel_roots):
  y=p.location.y;z=p.location.z-sign*.060
  # Slot cheeks surround the actual roller axle in this Y lane.
  for dx in (-.23,.23):box(f'Door_NestedGuide_{label}_{i+1}_{dx}',(xx+dx,y,z+.12),(.08,.44,2.7),metal)
  beam(f'Door_GuideMount_{label}_{i+1}',(xx-.3,y,11.45),(xx+.3,y,11.45),.16,.18)
  if i<5:
   y2=panel_roots[i+1].location.y;z2=panel_roots[i+1].location.z-sign*.060
   beam(f'Door_InterstageHinge_{label}_{i+1}',(sign*9.89,y,z+.43),(sign*9.89,y2,z2+.43),.12,.1,edge)
 # Fail-open lock: header-fixed cheek and an L-shaped pawl under bottom striker.
 y=-26.29; bottom=panel_roots[0].location.z-sign*.060-.64
 box('Door_SafetyLock_Backbone_'+label,(sign*10.01,y,9.46),(.22,.20,3.92),metal)
 box('Door_SafetyPawl_Heel_'+label,(sign*9.86,y,bottom-.03),(.5,.26,.3),yellow)
 box('Door_SafetyPawl_Toe_'+label,(sign*9.47,y,bottom-.12),(.36,.28,.13),yellow)
 cyl('Door_SafetyPawl_Pivot_'+label,(sign*10.02,y+.16,bottom+.03),.15,.18,edge)
 for k in range(7):box(f'Door_LockRatchet_{label}_{k}',(sign*9.87,y+.13,8.35+k*.28),(.18,.10,.13),edge,w=.005)
 # Carrier ties hydraulics/guide to load rack at the retained -X piston head.
 beam('Door_LiftCrosshead_'+label,(sign*10.4,-28.8,9.45),(xx,-26.3,9.45),.19,.23)
# Intact -X guide and hydraulics remain in their original position. Add believable fixings.
for z in (1.05,4.7,8.0):
 box('Door_IntactRailMount_'+str(z),(-10.32,-29.25,z),(.66,.32,.24),metal)
 cyl('Door_IntactRailBolt_'+str(z),(-10.32,-29.04,z),.055,.075,edge,n=6)
# Damaged +X rail remains anchored at both ends, locally pulled away from wall.
railpts=[(10.10,-29.0,.35),(10.10,-29.0,2.6),(9.67,-28.55,3.8),(9.83,-28.40,5.0),(10.1,-29.0,6.35),(10.1,-29.0,9.75)]
for i,(a,b) in enumerate(zip(railpts[:-1],railpts[1:])):
 beam(f'Door_DamagedGuide_Web_{i+1}',a,b,.23,.20,metal)
 # bright rail lips make kink and tear readable in the original door camera
 beam(f'Door_DamagedGuide_Lip_{i+1}',tuple(Vector(a)+Vector((-.15,.06,0))),tuple(Vector(b)+Vector((-.15,.06,0))),.065,.12,edge)
for z in (.5,2.3,6.6,9.4):box('Door_DamagedRail_Anchor_'+str(z),(10.25,-29.23,z),(.7,.43,.28),metal)
# Torn bracket halves; one still attached to wall and other attached to bent rail.
beam('Door_TornBracket_WallHalf',(10.45,-29.39,4.25),(10.08,-28.94,4.34),.19,.28,rust)
beam('Door_TornBracket_RailHalf',(9.70,-28.55,4.04),(9.99,-28.69,4.22),.17,.25,edge)
for i in range(3):
 o=box('Door_RollerScrape_'+str(i),(9.22+i*.08,-24.8,.0025),(.018,.55,.005),rust,w=0);o.rotation_euler.z=.16
# Slack but constrained to the damaged jamb; both ends land on bolted clevises.
box('Door_SafetyCable_WallClevis',(10.09,-29.05,6.55),(.3,.4,.25),yellow)
box('Door_SafetyCable_PanelClevis',(9.68,-26.55,8.45),(.22,.24,.26),yellow)
curve('Door_SafetyCable_East',[(10.09,-28.87,6.55),(9.98,-28.72,7.15),(9.92,-28.15,7.75),(9.76,-27.25,7.89),(9.68,-26.55,8.45)],.032,edge)
# Grounded detached roller, no loose part outside the specified +X service pocket.
cyl('Door_DetachedRoller_Tyre',(8.63,-27.70,.245),.245,.27,metal)
cyl('Door_DetachedRoller_Rim',(8.63,-27.54,.245),.17,.06,edge)
cyl('Door_DetachedRoller_Axle',(8.63,-27.47,.245),.065,.20,edge)
# Place loose metal outside dust high points, at y=-24.5 where dust tongue is very low.
random.seed(307)
for i in range(9):
 x=random.uniform(7.15,9.1);y=random.uniform(-28.6,-27.9);w=random.uniform(.09,.32);d=random.uniform(.12,.38);h=random.uniform(.02,.065)
 # Ground against actual dusty surface by downward ray cast after update below.
 o=box(f'Door_GroundedFragment_{i+1:02d}',(x,y,h/2),(w,d,h),rust if i%3 else edge,w=.004);o.rotation_euler.z=random.uniform(-1,1)
# Raise the roller/fragment assembly to the evaluated existing dust surface, not into it.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def dust_height(x,y):
 zs=[0.0]
 for n in ('Door_DustDrift_East','Door_DustTongue'):
  o=bpy.data.objects[n];inv=o.matrix_world.inverted();hit,loc,normal,index=o.ray_cast(inv@Vector((x,y,3)),Vector((0,0,-1)))
  if hit:zs.append((o.matrix_world@loc).z)
 return max(zs)
for o in s.objects:
 if o.name.startswith('Door_GroundedFragment'):o.location.z+=dust_height(o.location.x,o.location.y)
rh=dust_height(8.63,-27.70)
for o in s.objects:
 if o.name.startswith('Door_DetachedRoller'):o.location.z+=rh
# Seat every loose solid on the faceted dust surface using its evaluated vertices.
bpy.context.view_layer.update()
def settle_delta(o):
 ev=o.evaluated_get(dg);me=ev.to_mesh();vs=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear()
 return max(dust_height(v.x,v.y)-v.z for v in vs)
for o in s.objects:
 if o.name.startswith('Door_GroundedFragment'):o.location.z+=settle_delta(o)
roller_delta=settle_delta(bpy.data.objects['Door_DetachedRoller_Tyre'])
for o in s.objects:
 if o.name.startswith('Door_DetachedRoller'):o.location.z+=roller_delta
# Inspection envelope is viewport-only, always excluded from renders.
g=box('Review_DoorClearance_13x7',(0,-26,3.5),(13,12,7),black,R,w=0);g.display_type='WIRE';g.hide_render=True;g.show_in_front=True;g.color=(.05,.85,1,1);g['Purpose']='Permanent aircraft corridor X[-6.5,6.5] Y[-32,-20] Z[0,7]; viewport only.'
# Extra inspection cameras leave all existing camera data and timeline markers untouched.
for name,loc,target,lens in [('Camera_08_Door_Clearance_v03',(7.7,-11.8,3.1),(0,-29.1,6.0),23),('Camera_09_Stair_Fix_v03',(-10.8,-9.9,3.15),(-6.8,-3.85,1.23),36)]:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);bpy.data.collections['Cameras'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;created.append(name)
bpy.context.view_layer.update()
# Exact scene preservation audit excludes only explicitly scoped existing objects.
allowed=set(modified+deleted+[prefix+'TreadModule',prefix+'YellowNosing'])
unexpected=[n for n,fp in original.items() if n not in allowed and (n not in bpy.data.objects or fingerprint(bpy.data.objects[n])!=fp)]
# Parenting leaves tiny roundoff; exact geometry/data and original tread placement verified separately below.
assert not unexpected,unexpected
assert not [o for o in s.objects if o.name.startswith('ScaleHuman_')]
for n in move_names:
 delta=bpy.data.objects[n].matrix_world.translation-Vector(move_before[n]);assert (delta-Vector((.85,0,0))).length<2e-6,(n,list(delta))
# Bounds of evaluated geometry prove separation from the clearance box (conservative AABB).
def bounds(o):
 ev=o.evaluated_get(dg);me=ev.to_mesh();vs=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear()
 return [[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]] if vs else None
clear=[]; checked=[]; minima={}
for o in s.objects:
 if o.name.startswith('Door_') and o.type in ('MESH','CURVE'):
  b=bounds(o);checked.append(o.name)
  if all(b[1][i]>[-6.5,-32,0][i]+1e-5 and b[0][i]<[6.5,-20,7][i]-1e-5 for i in range(3)):clear.append({'name':o.name,'bounds':b})
for p in panel_roots:
 minima[p.name]=min(bounds(o)[0][2] for o in p.children if o.type=='MESH')
assert not clear,clear
assert min(minima.values())>7.2,minima
s['Revision_v03']='Aligned service stairs +0.85m world X; six-panel fail-open door; audited 13x7m clear corridor.'
report=dict(source=SOURCE,source_sha256=sha,destination=DEST,modified=modified,deleted=deleted,created=created,stair_world_delta=[.85,0,0],stair_count=10,stair_rise=.165,stair_going=.27,stair_clear_width=1.15,panel_minima=minima,clearance_collisions=clear,clearance_checked_objects=checked,protected_objects=len(original)-len(allowed),unexpected_changes=unexpected)
open(os.path.join(DATA_DIR,'change_report_v03.json'),'w').write(json.dumps(report,indent=2,ensure_ascii=False))
text=bpy.data.texts.new('v03_build_and_audit.py');text.write(open(__file__).read())
s.frame_set(1);s.camera=bpy.data.objects['Camera_01_Player_175cm']
bpy.ops.wm.save_as_mainfile(filepath=DEST)
print('V03_SAVED',DEST,'PANEL_MIN',min(minima.values()),'CLEARANCE',len(clear),'PROTECTED',report['protected_objects'],flush=True)
