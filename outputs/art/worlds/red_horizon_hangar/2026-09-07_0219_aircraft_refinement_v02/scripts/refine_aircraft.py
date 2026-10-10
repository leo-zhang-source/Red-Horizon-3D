import bpy,bmesh,math,os,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from math import pi
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
RUN_DIR=os.path.dirname(SCRIPT_DIR)
ROOT=str(next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file()))
MODEL_DIR=os.path.join(RUN_DIR,'models')
RENDER_DIR=os.path.join(RUN_DIR,'renders','final')
REPORT_DIR=os.path.join(RUN_DIR,'reports')
DATA_DIR=os.path.join(RUN_DIR,'data')
SOURCE=os.path.join(ROOT,'outputs','2026-09-06_2009_base_build_v01','models','Red_Horizon_ARES07_01.blend')
DEST=os.path.join(MODEL_DIR,'Red_Horizon_ARES07_Aircraft_v02.blend')
s=bpy.context.scene
A=bpy.data.collections['Aircraft']; P=bpy.data.collections['Props']; M=bpy.data.collections['Machinery']
changes=[]
def fingerprint(o):
 d={'type':o.type,'matrix':[list(r) for r in o.matrix_world],'data':o.data.name if o.data else None,'materials':[m.name for m in o.data.materials] if hasattr(o.data,'materials') else []}
 if o.type=='MESH':d['geometry']=[list(v.co) for v in o.data.vertices];d['faces']=[list(p.vertices) for p in o.data.polygons]
 if o.type=='CURVE':d['radius']=o.data.bevel_depth;d['curves']=[[list(p.co)+list(p.handle_left)+list(p.handle_right) for p in sp.bezier_points] for sp in o.data.splines]
 if o.type=='CAMERA':d['lens']=o.data.lens;d['ortho']=o.data.ortho_scale
 if o.type=='LIGHT':d['light']=[o.data.energy,list(o.data.color),o.data.type,o.data.size if o.data.type=='AREA' else 0]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
originals={o.name:fingerprint(o) for o in s.objects}
control_material=bpy.data.materials['Glass | control room']
def mat_signature(m):
 return [(n.name,n.type,[(i.name,str(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]) for n in m.node_tree.nodes]
control_before=mat_signature(control_material)
source_sha=hashlib.sha256(open(SOURCE,'rb').read()).hexdigest()
before_corners=[o.matrix_world@Vector(v) for o in A.objects if o.type=='MESH' for v in o.bound_box]
before_bounds=[[min(v[i] for v in before_corners) for i in range(3)],[max(v[i] for v in before_corners) for i in range(3)]]
def mats(name,color,metal=.5,rough=.5):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return m
# Materials are aircraft-specific; shared building / prop finishes are not edited.
armor=bpy.data.materials['Armor | oxidised oxblood'].copy();armor.name='Aircraft | main oxblood armor'
armor.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.56
secondary=mats('Aircraft | secondary burnt umber armor',(.145,.042,.026),.55,.48)
service=mats('Aircraft | removable muted copper panels',(.29,.10,.058),.58,.43)
metal=mats('Aircraft | load-bearing gunmetal',(.105,.132,.139),.7,.39)
edge=mats('Aircraft | worn machined rims',(.24,.28,.285),.72,.34)
black=mats('Aircraft | rubber seals and recesses',(.014,.021,.024),.12,.77)
seatmat=mats('Aircraft | cockpit interior',(.12,.135,.13),.05,.85)
yellow=bpy.data.materials['Markings | faded safety ochre'];white=bpy.data.materials['Markings | aged ivory']
def assign(o,m):
 if o.data.users>1:o.data=o.data.copy()
 o.data.materials.clear();o.data.materials.append(m)
def bevel(o,w=.035):
 for m in list(o.modifiers):
  if m.type=='BEVEL':o.modifiers.remove(m)
 if w:
  b=o.modifiers.new('Consistent machined edge','BEVEL');b.width=w;b.segments=2;b.limit_method='ANGLE'
 return o
def norm(me):
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
def mesh(name,verts,faces,mat,col=A,w=.03):
 me=bpy.data.meshes.new(name+'_Mesh_v02');me.from_pydata(verts,[],faces);me.update();norm(me)
 if name in bpy.data.objects:
  o=bpy.data.objects[name];o.data=me;o.matrix_world=Matrix.Identity(4)
  for m in list(o.modifiers):o.modifiers.remove(m)
 else:o=bpy.data.objects.new(name,me);col.objects.link(o)
 me.materials.append(mat);bevel(o,w);return o
def box(name,loc,size,mat=metal,col=A,w=.025):
 x,y,z=[a/2 for a in size]
 v=[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)]
 o=mesh(name,v,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],mat,col,w);o.location=loc;return o
def beam(name,a,b,w=.08,d=None,mat=metal,col=A):
 a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(w,d or w,(b-a).length),mat,col,min(.02,w*.18));o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def cyl(name,loc,r,length,mat=metal,axis=(0,0,1),n=12,col=A):
 bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=length,location=loc)
 o=bpy.context.object;o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o);o.data.materials.append(mat);o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();bevel(o,min(.012,r*.1));return o
def extrude_panel(name,points,offset,mat):
 n=len(points);vs=[tuple(p) for p in points]+[tuple(Vector(p)+Vector(offset)) for p in points]
 return mesh(name,vs,[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat,w=.012)
def bars_mesh(name,segments,width,mat):
 # A single editable frame object comprised only of its perimeter members.
 verts=[];faces=[]
 for a,b in segments:
  a,b=Vector(a),Vector(b);q=(b-a).to_track_quat('Z','Y');mid=(a+b)/2;L=(b-a).length
  points=[(-width/2,-width/2,-L/2),(-width/2,-width/2,L/2),(-width/2,width/2,-L/2),(-width/2,width/2,L/2),(width/2,-width/2,-L/2),(width/2,-width/2,L/2),(width/2,width/2,-L/2),(width/2,width/2,L/2)]
  j=len(verts);verts.extend(tuple(mid+q@Vector(p)) for p in points)
  faces.extend(tuple(j+i for i in f) for f in [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)])
 return mesh(name,verts,faces,mat,w=.008)
# 1. Delete only the 12 named human components. Retain all shared materials.
removed=[]
for o in list(bpy.data.objects):
 if o.name.startswith('ScaleHuman_'):removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
changes.append('Removed %d ScaleHuman mesh objects; shared materials retained.'%len(removed))
# 2. Rebuild the defective crossing canopy section as a thin, closed glass shell.
rows=[(-4.21,.50,2.57,2.595,2.635),(-2.38,.865,2.96,3.40,3.59),(-.79,.80,2.91,3.25,3.44)]
verts=[]
for y,w,zbase,zshoulder,ztop in rows:
 verts.extend([(-w,y,zbase),(-w,y,zshoulder),(-w*.63,y,ztop),(w*.63,y,ztop),(w,y,zshoulder),(w,y,zbase)])
faces=[]
for j in range(2):
 for k in range(5):faces.append((j*6+k,j*6+k+1,(j+1)*6+k+1,(j+1)*6+k))
faces += [tuple(range(5,-1,-1)),tuple(range(12,18))]
glass=bpy.data.materials['Glass | cockpit blue black']
g=glass.node_tree.nodes.get('Principled BSDF')
g.inputs['Base Color'].default_value=(.42,.64,.70,1);g.inputs['Metallic'].default_value=0;g.inputs['Roughness'].default_value=.055;g.inputs['IOR'].default_value=1.46;g.inputs['Transmission Weight'].default_value=.98;g.inputs['Alpha'].default_value=1;g.inputs['Coat Weight'].default_value=.08;g.inputs['Coat Roughness'].default_value=.045
# Surface Render Method affects Eevee; Cycles uses physical transmission through geometry.
canopy=mesh('Aircraft_CanopyGlass',verts,faces,glass,w=0)
sol=canopy.modifiers.new('Armored glass thickness 12mm','SOLIDIFY');sol.thickness=.012;sol.offset=-1;sol.use_even_offset=True
bevel(canopy,.002)
canopy['GlassConstruction']='Recalculated outward normals, no bottom pane, 12mm solidified shell; no overlapping solid frame inside.'
# Perimeter coaming: an open ring, replacing the previous solid obstructing volume.
outer=[(-.57,-4.26,2.54),(-.95,-2.38,2.93),(-.88,-.70,2.88),(.88,-.70,2.88),(.95,-2.38,2.93),(.57,-4.26,2.54)]
inner=[(-.41,-4.10,2.54),(-.76,-2.38,2.93),(-.70,-.85,2.88),(.70,-.85,2.88),(.76,-2.38,2.93),(.41,-4.10,2.54)]
v=outer+inner+[(x,y,z-.13) for x,y,z in outer]+[(x,y,z-.13) for x,y,z in inner];f=[]
for i in range(6):
 j=(i+1)%6;f += [(i,j,6+j,6+i),(12+i,18+i,18+j,12+j),(i,12+i,12+j,j),(6+i,6+j,18+j,18+i)]
mesh('Aircraft_CanopyArmoredFrame',v,f,metal,w=.012)
# Gaskets sit on the mounting rim; roof frame is offset outside the glazing surface.
left=[(-r[1],r[0],r[2]-.005) for r in rows];right=[(r[1],r[0],r[2]-.005) for r in rows]
bars_mesh('Aircraft_Canopy_RimGaskets',list(zip(left,left[1:]))+list(zip(right,right[1:]))+[(left[0],right[0]),(left[-1],right[-1])],.036,black)
beam('Aircraft_CanopyCenterSpine',(0,-4.21,2.675),(0,-2.38,3.63),.060,mat=metal)
beam('Aircraft_Canopy_SpineSeal',(0,-4.21,2.649),(0,-2.38,3.604),.037,mat=black)
mid=[(-.90,-2.38,2.98),(-.90,-2.38,3.42),(-.55,-2.38,3.635),(.55,-2.38,3.635),(.90,-2.38,3.42),(.90,-2.38,2.98)]
bars_mesh('Aircraft_CanopyRearHoop',list(zip(mid,mid[1:])),.065,metal)
back=[(-.835,-.77,2.92),(-.835,-.77,3.27),(-.51,-.77,3.48),(.51,-.77,3.48),(.835,-.77,3.27),(.835,-.77,2.92)]
bars_mesh('Aircraft_Canopy_AftSealFrame',list(zip(back,back[1:])),.06,metal)
# Local cockpit cavity: cut only hidden central top of fuselage, leave exterior outline unchanged.
cp=[(-.50,-4.25),(-.90,-2.38),(-.82,-.74),(.82,-.74),(.90,-2.38),(.50,-4.25)]
cv=[(x,y,z) for z in [2.18,3.85] for x,y in cp];n=6
cf=[tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
cutter=mesh('Aircraft_CockpitCavity_Construction',cv,cf,black,w=0)
main=bpy.data.objects['Aircraft_Main'];assign(main,armor)
bo=main.modifiers.new('Recess for functional cockpit interior','BOOLEAN');bo.operation='DIFFERENCE';bo.solver='EXACT';bo.object=cutter
# Apply this small structural cut so no hidden cutter is required in exported geometry.
bpy.context.view_layer.objects.active=main;main.select_set(True)
bpy.ops.object.modifier_move_up(modifier=bo.name)
bpy.ops.object.modifier_apply(modifier=bo.name);bpy.data.objects.remove(cutter,do_unlink=True)
box('Aircraft_Cockpit_Tub',(0,-2.15,2.25),(1.17,2.45,.13),black,w=.04)
box('Aircraft_Cockpit_SeatBase',(0,-1.62,2.51),(.52,.64,.22),seatmat,w=.055)
seat=box('Aircraft_Cockpit_SeatBack',(0,-1.16,2.92),(.52,.17,.69),seatmat,w=.045);seat.rotation_euler.x=-.12
box('Aircraft_Cockpit_Headrest',(0,-1.13,3.24),(.33,.18,.18),black,w=.035)
for x in [-.14,.14]:box('Aircraft_Cockpit_RestraintStrap',(x,-1.266,2.93),(.045,.025,.49),white,w=.004)
box('Aircraft_Cockpit_InstrumentCowl',(0,-3.10,2.86),(1.02,.43,.25),black,w=.045)
display=mats('Aircraft | dim cockpit display',(.045,.19,.20),.1,.4);dp=display.node_tree.nodes.get('Principled BSDF');dp.inputs['Emission Color'].default_value=(.035,.18,.2,1);dp.inputs['Emission Strength'].default_value=.5
box('Aircraft_Cockpit_Display',(0,-2.878,2.86),(.53,.017,.13),display,w=.01)
changes.append('Glazing rebuilt; open frame, inset cockpit tub / seat / instruments, physically transmissive tinted glass.')
# 3. Keep curve objects and datablocks; edit their existing control points and handles.
def curve_points(name,points,radius):
 o=bpy.data.objects[name];sp=o.data.splines[0]
 if len(sp.bezier_points)<len(points):sp.bezier_points.add(len(points)-len(sp.bezier_points))
 assert len(sp.bezier_points)==len(points)
 o.data.bevel_depth=radius;o.data.bevel_resolution=2;o.data.resolution_u=24
 for p,co in zip(sp.bezier_points,points):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 bpy.context.view_layer.update()
 for p in sp.bezier_points:
  l=p.handle_left.copy();r=p.handle_right.copy();p.handle_left_type='FREE';p.handle_right_type='FREE';p.handle_left=l;p.handle_right=r
 return o,sp
points=[(-9.10,-1,.4),(-8.65,-1.6,.11),(-8.70,-2.65,.031),(-6.7,-3.3,.031),(-4.25,-3.7,.031),(-2.8,-3.5,.08),(-2.05,-3.2,.7),(-1.61,-3.05,1.96)]
cable,sp=curve_points('PowerCable_ToAircraft',points,.025)
for p in sp.bezier_points:
 if p.co.z<.04:p.handle_left.z=p.co.z;p.handle_right.z=p.co.z
sp.bezier_points[1].handle_right.z=.04
sp.bezier_points[5].handle_left.z=.031;sp.bezier_points[5].handle_right.z=.16
sp.bezier_points[6].handle_right=(-1.99,-3.18,1.05)
sp.bezier_points[-1].handle_left=(-1.91,-3.05,1.96);sp.bezier_points[-1].handle_right=(-1.45,-3.05,1.96)
# An anchored supply gland and a recessed fuselage flange explain both cable ends.
cyl('ServicePower_OutputFlange',(-9.335,-1,.4),.14,.12,metal,(1,0,0),col=M)
cyl('ServicePower_StrainRelief',(-9.17,-1,.4),.064,.25,black,(1,0,0),col=M)
box('Aircraft_ServiceSocketMount',(-1.255,-3.05,1.96),(.12,.40,.40),secondary,w=.035)
cyl('Aircraft_ServiceSocketFlange',(-1.346,-3.05,1.96),.15,.12,edge,(1,0,0))
cyl('Aircraft_ServiceSocketPlug',(-1.455,-3.05,1.96),.095,.17,black,(1,0,0))
cyl('Aircraft_ServiceSocketLockRing',(-1.43,-3.05,1.96),.108,.045,yellow,(1,0,0))
cyl('Aircraft_ServiceSocketBoot',(-1.565,-3.05,1.96),.049,.16,black,(1,0,0))
# Existing damaged wire was unanchored in the missing wall. Attach to surviving column.
curve_points('Damage_HangingPowerCable',[(-17.065,18,9.28),(-16.8,18.5,7.4),(-15.8,19.3,5.7),(-16.15,19.5,4.4)],.033)
box('Damage_CableJunctionBox',(-17.125,18,9.65),(.25,.47,.5),metal,col=M,w=.03)
cyl('Damage_CableJunctionGland',(-17.065,18,9.33),.067,.18,black,col=M)
changes.append('Existing power / hanging wire curves rerouted, ground handles flattened, both power ends fitted with connectors. Crane cables untouched.')
# 4. Main medium-size transitions / structural hierarchy.
for o in list(A.objects):
 if o.type!='MESH' or o.name.startswith('Aircraft_Canopy') or o.name.startswith('Aircraft_Cockpit'):continue
 for mod in o.modifiers:
  if mod.type=='BEVEL':mod.width=min(mod.width,.04);mod.segments=2
 if o.data.materials and o.data.materials[0].name=='Armor | oxidised oxblood':assign(o,armor)
# A separate sensor fairing / access cap follows the original nose slope.
extrude_panel('Aircraft_NoseDorsalAccess', [(-.105,-6.01,2.07),(-.45,-4.59,2.445),(.45,-4.59,2.445),(.105,-6.01,2.07)],(0,0,.025),secondary)
beam('Aircraft_NoseAccessRearSeam',(-.47,-4.55,2.465),(.47,-4.55,2.465),.028,mat=metal)
for side in [-1,1]:
 label='Port' if side<0 else 'Starboard'
 # Conformal flank access panel (fuselage widens from .87 to 1.266 metres).
 extrude_panel('Aircraft_'+label+'_NoseCheekPanel',[(side*.872,-4.32,1.91),(side*1.269,-2.91,1.84),(side*1.269,-2.91,2.54),(side*.872,-4.32,2.27)],(side*.035,0,0),service)
 # Root fairing: bridge the fuselage shoulder into the engine mount, no free wall blocks.
 pts=[(side*1.04,-1.57,2.79),(side*1.57,-1.11,2.73),(side*2.70,-.48,2.64),(side*2.80,.20,2.82),(side*1.33,.45,2.86)]
 extrude_panel('Aircraft_'+label+'_WingRootFairing',pts,(0,0,-.13),secondary)
 # Broad shear plate visible at the inboard wing / pod junction.
 extrude_panel('Aircraft_'+label+'_WingRootShearPlate',[(side*1.3,-.8,2.18),(side*2.7,.12,2.20),(side*2.7,1.48,2.2),(side*1.3,1.2,2.18)],(0,0,.08),metal)
 # Replace box-like engine armor with a faceted, tapered cover in the same bounds.
 sections=[(-.5,.65,1.80,2.70),(.15,.73,1.8,2.83),(2.13,.73,1.8,2.83),(2.5,.62,1.87,2.70)]
 vs=[]
 for y,w,bot,top in sections:
  cx=side*2.15;vs.extend([(cx-w*.75,y,bot),(cx+w*.75,y,bot),(cx+w,y,bot+.17),(cx+w,y,top-.17),(cx+w*.75,y,top),(cx-w*.75,y,top),(cx-w,y,top-.17),(cx-w,y,bot+.17)])
 fs=[tuple(range(7,-1,-1))]+[(j*8+k,j*8+(k+1)%8,(j+1)*8+(k+1)%8,(j+1)*8+k) for j in range(3) for k in range(8)]+[tuple(range(24,32))]
 engname='Aircraft_EngineArmor' if side<0 else 'Aircraft_EngineArmor.001'
 mesh(engname,vs,fs,armor,w=.035)
 # Two bolted saddle straps, supported by wing root. Flat caps + bevel transitions.
 for j,y in enumerate([.38,1.91]):
  seg=[((side*1.47,y,2.66),(side*1.65,y,2.87)),((side*1.65,y,2.87),(side*2.65,y,2.87)),((side*2.65,y,2.87),(side*2.85,y,2.66))]
  bars_mesh('Aircraft_'+label+'_PodSaddle_%d'%j,seg,.085,metal)
  for x in [side*1.65,side*2.65]:cyl('Aircraft_'+label+'_SaddleBolt',(x,y,2.925),.052,.018,edge,n=6)
 # Existing hinge axis receives two visible load tabs attached to the wing.
 for j,x in enumerate([3.1,4.08]):
  y=2.49+(x-3.1)*.18
  box('Aircraft_'+label+'_FlapHingeTab_%d'%j,(side*x,y,2.365),(.24,.29,.10),metal,w=.018)
 # A belly trunnion and torque links explain the existing landing-gear load path.
for tag,x,y in [('Nose',0,-4.3),('Port',-2.15,2.7),('Starboard',2.15,2.7)]:
 top=1.42 if tag=='Nose' else 1.39
 box('Aircraft_'+tag+'_GearMountPlate',(x,y+.21,top),(.60,.72,.16),metal,w=.03)
 cyl('Aircraft_'+tag+'_GearTrunnion',(x,y+.20,top-.08),.145,.66,edge,(1,0,0))
 cyl('Aircraft_'+tag+'_WheelAxle',(x,y,.40),.105,.58,metal,(1,0,0))
 for side in [-1,1]:
  sx=x+side*.16
  beam('Aircraft_'+tag+'_TorqueLinkLower',(sx,y,.70),(sx,y-.21,.96),.070,mat=metal)
  beam('Aircraft_'+tag+'_TorqueLinkUpper',(sx,y-.21,.96),(sx,y+.12,1.22),.070,mat=metal)
  cyl('Aircraft_'+tag+'_TorqueJoint',(sx,y-.21,.96),.069,.055,edge,(1,0,0))
changes.append('Added conformal nose access / cheek panels, root fairings and shear plates, tapered engine covers, saddle straps and gear trunnions / torque links.')
# 5. Existing details get targeted material and edge hierarchy, not wholesale clutter.
for o in list(A.objects):
 if o.type!='MESH':continue
 if o.name.startswith(('Aircraft_WingServicePanel',)):assign(o,service)
 if o.name.startswith(('Aircraft_DorsalAccessPlate','Aircraft_IntakeSurround','Aircraft_FlapHinge')):assign(o,metal)
 if o.name.startswith(('Aircraft_DorsalCoolingLouver','Aircraft_IntakeVane')):assign(o,edge)
 if o.name.startswith('Aircraft_IntakeVane'):o.scale.x=1.18
 if o.name.startswith('Aircraft_EngineBand'):assign(o,metal if o.name.endswith(('.001','.003','.006','.008')) else edge)
# Engine exhausts become genuine rings with a 17 cm dark recess.
for suffix in ['', '.001']:
 o=bpy.data.objects['Aircraft_ExhaustRim'+suffix];cx=o.location.x;vs=[];n=24
 for yy,r in [(4.83,.76),(5.11,.76),(4.83,.60),(5.11,.60)]:
  vs.extend([(cx+r*math.cos(2*pi*i/n),yy,2.03+r*math.sin(2*pi*i/n)) for i in range(n)])
 fs=[]
 for i in range(n):
  j=(i+1)%n;fs.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(n+i,n+j,3*n+j,3*n+i),(i,2*n+i,2*n+j,j)])
 mesh(o.name,vs,fs,metal,w=.013)
 bpy.data.objects['Aircraft_ExhaustRecess'+suffix].location.y=4.925
 bpy.data.objects['Aircraft_ExhaustInner'+suffix].location.y=4.955
changes.append('Existing grilles / louvers / hinges / service panels separated through local finish; exhausts recessed.')
# Preserve all main cameras, lights and surrounding assets exactly.
allowed=set(o.name for o in A.objects)|set(removed)|{'PowerCable_ToAircraft','Damage_HangingPowerCable'}
violations=[]
for name,fp in originals.items():
 if name in allowed:continue
 o=bpy.data.objects.get(name)
 if not o or fingerprint(o)!=fp:violations.append(name)
assert not violations,violations
assert mat_signature(control_material)==control_before,'Control room glass modified'
assert not any(o.name.startswith('ScaleHuman_') for o in bpy.data.objects)
assert bpy.data.objects['Aircraft_CanopyGlass'].data.materials[0]==glass
assert hashlib.sha256(open(SOURCE,'rb').read()).hexdigest()==source_sha
# Improve transmissive-ray convergence only; no changes to light powers / colors / exposure.
s.cycles.max_bounces=max(s.cycles.max_bounces,10);s.cycles.transmission_bounces=8;s.cycles.transparent_max_bounces=12;s.cycles.use_denoising=True
s['RefinementVersion']='Aircraft_v02_20260907';s['OriginalFileSHA256']=source_sha
s.frame_set(1);s.camera=bpy.data.objects['Camera_01_Player_175cm']
s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=100;s.cycles.samples=64
s.render.filepath=os.path.join(RENDER_DIR,'01_Player_v02.png')
# Retain useful original embedded scripts but add this exact revision for provenance.
t=bpy.data.texts.get('refine_aircraft_v02.py') or bpy.data.texts.new('refine_aircraft_v02.py');t.clear();t.write(open(__file__).read())
for filename,path in [('修改说明.md',os.path.join(REPORT_DIR,'修改说明.md')),('validate_refinement.py',os.path.join(SCRIPT_DIR,'validate_refinement.py')),('render_review.py',os.path.join(SCRIPT_DIR,'render_review.py'))]:
 if os.path.isfile(path):
  txt=bpy.data.texts.get('v02_'+filename) or bpy.data.texts.new('v02_'+filename);txt.clear();txt.write(open(path).read())
if '交付说明.md' in bpy.data.texts and os.path.isfile(os.path.join(REPORT_DIR,'修改说明.md')):
 bpy.data.texts['交付说明.md'].clear();bpy.data.texts['交付说明.md'].write(open(os.path.join(REPORT_DIR,'修改说明.md')).read())
bpy.ops.wm.save_as_mainfile(filepath=DEST)
report={'source':SOURCE,'source_sha256':source_sha,'output':DEST,'removed':removed,'changes':changes,'original_fingerprints':originals,'allowed_modified':sorted(allowed),'before_bounds':before_bounds,'untouched_violations':violations,'control_room_material_preserved':True}
with open(os.path.join(DATA_DIR,'change_manifest.json'),'w') as f:json.dump(report,f,indent=2)
print('REFINEMENT_SAVED',DEST,flush=True)
if os.environ.get('RH_RENDER')=='1':
 for frame,name in [(1,'01_Player_v02.png'),(2,'02_Overview_v02.png')]:
  s.frame_set(frame);s.render.filepath=os.path.join(RENDER_DIR,name);s.render.resolution_percentage=65;s.cycles.samples=24;bpy.ops.render.render(write_still=True)
