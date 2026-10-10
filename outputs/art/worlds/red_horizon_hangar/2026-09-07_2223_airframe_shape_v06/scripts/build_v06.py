import bpy,bmesh,math,json,hashlib,ast
from pathlib import Path
from mathutils import Vector,Matrix
BATCH=Path(__file__).resolve().parents[1];ROOT=BATCH.parent
SOURCE=ROOT/'2026-09-07_1826_exhaust_cannon_detail_v05/models/Red_Horizon_ARES07_Aircraft_v05.blend';DEST=BATCH/'models/Red_Horizon_ARES07_Aircraft_v06.blend'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene;A=bpy.data.collections['Aircraft'];P=bpy.data.collections['Props'];modified=set()
metal=bpy.data.materials['Aircraft | load-bearing gunmetal'];edge=bpy.data.materials['Aircraft | worn machined rims'];black=bpy.data.materials['Aircraft | rubber seals and recesses'];red=bpy.data.materials['Aircraft | secondary burnt umber armor'];armor=bpy.data.materials['Aircraft | main oxblood armor'];gray=bpy.data.materials['Metal | aged graphite'];yellow=bpy.data.materials['Markings | faded safety ochre']
F=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
tree=ast.parse((ROOT/'2026-09-07_1342_local_connections_v04/scripts/build_v04.py').read_text())
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in ['fingerprint','mesh','box','beam','cyl','worldverts']:exec(compile(ast.Module(body=[n],type_ignores=[]),'helpers','exec'))
before={o.name:fingerprint(o) for o in s.objects};oldnames=set(bpy.data.objects.keys());sourcehash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
# Eight-sided armored sections, with additional longitudinal stations rather than subdivision smoothing.
# y, half-width, bottom, top, lower bevel height, upper bevel height
rows=[(-6.2,.16,1.85,2.04,.05,.06),(-5.92,.39,1.70,2.22,.11,.10),(-5.48,.63,1.53,2.38,.17,.14),(-4.92,.78,1.44,2.47,.21,.17),(-4.5,.82,1.43,2.45,.22,.19),(-2.8,1.30,1.42,2.90,.22,.19),(.3,1.45,1.42,2.82,.22,.19),(2.95,1.260714,1.556286,2.759429,.22,.19),(3.6,1.055,1.69,2.71,.19,.18),(4.2,.80,1.86,2.59,.15,.16),(4.8,.53,2.02,2.40,.09,.10),(5.3,.24,2.08,2.25,.05,.06)]
def ring(row):
 y,w,b,t,lo,hi=row
 return [(-.67*w,y,b),(.67*w,y,b),(w,y,b+lo),(w,y,t-hi),(.63*w,y,t),(-.63*w,y,t),(-w,y,t-hi),(-w,y,b+lo)]
def loft(n,rr,mat=armor,bevel=.018):
 vs=[v for r in rr for v in ring(r)];fs=[tuple(range(7,-1,-1))]
 for k in range(len(rr)-1):fs += [(k*8+j,k*8+(j+1)%8,(k+1)*8+(j+1)%8,(k+1)*8+j) for j in range(8)]
 fs.append(tuple(range(len(vs)-8,len(vs))));return mesh(n,vs,fs,mat,bevel=bevel)
def sample(y):
 for a,b in zip(rows,rows[1:]):
  if a[0]-1e-5<=y<=b[0]+1e-5:
   t=(y-a[0])/(b[0]-a[0]);return tuple(x+(z-x)*t for x,z in zip(a,b))
 raise ValueError(y)
main=loft('Aircraft_Main',rows)
for m in [red,metal,black]:main.data.materials.append(m)
for p in main.data.polygons:
 c=p.center
 # Mesh centers are updated explicitly before material assignment below.
main.data.update()
for p in main.data.polygons:
 c=p.center
 if c.y<-5.48:p.material_index=1
 if c.z<1.52 and c.y<-4.5:p.material_index=2
 if c.y>5.29:p.material_index=2
# Recreate the exact existing cockpit cavity; glass and frame are protected.
cp=[(-.50,-4.25),(-.90,-2.38),(-.82,-.74),(.82,-.74),(.90,-2.38),(.50,-4.25)]
cv=[(x,y,z) for z in [2.18,3.85] for x,y in cp];cf=[tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
c=mesh('Construction_Cockpit',cv,cf,black,bevel=0)
bpy.context.view_layer.objects.active=main;bo=main.modifiers.new('Preserved cockpit recess','BOOLEAN');bo.operation='DIFFERENCE';bo.solver='EXACT';bo.object=c
bpy.ops.object.modifier_move_up(modifier=bo.name);bpy.ops.object.modifier_apply(modifier=bo.name);bpy.data.objects.remove(c,do_unlink=True)
# A regular, non-self-crossing lower keel blends into the rising tail underside.
loft('Aircraft_BellyKeel',[(-5.4,.34,1.38,1.64,.06,.06),(-4.3,.56,1.23,1.57,.08,.08),(-2.6,.9,1.13,1.58,.1,.1),(2.8,.88,1.32,1.67,.08,.08),(3.65,.66,1.57,1.88,.07,.07),(4.7,.32,1.92,2.13,.05,.05)],metal,.012)
# Fit a removable top access panel to the new convex forebody, with a clean edge.
def dorsal(n,ys,widths,mat=red):
 top=[]
 for y,w in zip(ys,widths):
  z=sample(y)[3];top.extend([(-w,y,z+.019),(w,y,z+.019)])
 vs=top+[(x,y,z-.034) for x,y,z in top];N=len(top);fs=[]
 for k in range(len(ys)-1):
  a=2*k;fs.extend([(a,a+1,a+3,a+2),(N+a+2,N+a+3,N+a+1,N+a),(a,a+2,N+a+2,N+a),(a+1,N+a+1,N+a+3,a+3)])
 fs += [(0,N,N+1,1),(N-2,N-1,2*N-1,2*N-2)]
 return mesh(n,vs,fs,mat,bevel=.005)
dorsal('Aircraft_NoseDorsalAccess',[-5.40,-4.92,-4.57],[.26,.39,.42])
dorsal('Aircraft_NoseAccessRearSeam',[-4.565,-4.537],[.435,.435],metal)
# Recessed joint at radome / armored forebody boundary, seated on the shell.
r1=list(sample(-5.485));r2=list(sample(-5.455))
for rr in [r1,r2]:rr[1]+=.006;rr[2]-=.004;rr[3]+=.004
loft('Aircraft_Nose_RadomeJoint',[r1,r2],black,.002)
# Broad cheek chines explain the shoulder below the cockpit instead of tiny greebles.
for sign,label in [(-1,'Port'),(1,'Starboard')]:
 # The upper bevel of the nose is a real fitted surface.
 vs=[]
 for y in [-5.43,-4.92,-4.5]:
  rr=sample(y);w=rr[1];t=rr[3];hi=rr[5]
  vs.extend([(sign*w*.68,y,t-hi*.135+.008),(sign*w*.97,y,t-hi*.919+.008)])
 top=list(vs);vs += [(x,y,z-.028) for x,y,z in top];fs=[(0,1,3,2),(2,3,5,4),(6,8,9,7),(8,10,11,9),(0,6,7,1),(4,5,11,10),(0,2,8,6),(2,4,10,8),(1,7,9,3),(3,9,11,5)]
 mesh('Aircraft_'+label+'_NoseShoulderChine',vs,fs,armor,bevel=.005)
 # Existing structural links must lengthen as the central tail contracts.
 for j,y in enumerate([3.25,4.15,4.78]):
  rr=sample(y);inner=rr[1]-.045;z=min(2.345,rr[3]-.13)
  beam(f'Aircraft_{label}_TailRootBridge_{j}',(sign*inner,y,z),(sign*1.62,y,2.33),.16,metal)
 # Solid swept root fillet: inner edge embeds into the new shell, outer edge supports the fin sill.
 sections=[(2.97,1.20,2.54),(3.60,.99,2.49),(4.20,.74,2.40),(4.82,.49,2.30)]
 v=[]
 for y,inner,zi in sections:v.extend([(sign*inner,y,zi),(sign*1.395,y,2.605),(sign*1.51,y,2.49),(sign*inner,y,zi-.14)])
 f=[(3,2,1,0),(12,13,14,15)]
 for k in range(3):f += [(k*4+j,k*4+(j+1)%4,(k+1)*4+(j+1)%4,(k+1)*4+j) for j in range(4)]
 mesh('Aircraft_'+label+'_TailRootFairing',v,f,red,bevel=.012)
# Central dorsal tail panels taper with the body, ending before a compact terminal bulkhead.
dorsal('Aircraft_Tail_DorsalServiceSkin',[3.08,3.60,4.20,4.80,5.18],[.60,.48,.34,.20,.08],red)
# A narrow dark trailing bulkhead replaces the broad featureless red end visually.
rr=sample(5.285);rr=list(rr);rr[0]=5.292;rr2=list(sample(5.3));rr2[0]=5.30
loft('Aircraft_Tail_TerminalBulkhead',[rr,rr2],metal,.003)
bpy.context.view_layer.update()
# Freeze the entire protected scene, including all earlier local fixes.
violations=[n for n,v in before.items() if n not in modified and fingerprint(bpy.data.objects[n])!=v];assert not violations,violations
jobs=[('01_Front_Quarter',(-8.8,-12.2,5.4),(0,-.9,2.25),42),('02_Nose_Close',(-3.4,-8.5,3.5),(0,-4.55,2.2),46),('03_Tail_Quarter',(-6.3,9.1,4.7),(0,3.1,2.55),45),('04_Rear_Profile',(0,10.6,3.25),(0,2.5,2.75),32)]
for key,loc,target,lens in jobs:
 d=bpy.data.cameras.new('Camera_v06_'+key);o=bpy.data.objects.new(d.name,d);bpy.data.collections['Cameras'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
r=dict(source=str(SOURCE),source_sha256=sourcehash,output=str(DEST),modified=sorted(modified),created=sorted(set(bpy.data.objects.keys())-oldnames),protected_count=len(before)-len(modified),protected_violations=violations,jobs=jobs,sections=rows)
(BATCH/'data/change_manifest.json').write_text(json.dumps(r,indent=2));t=bpy.data.texts.new('build_v06.py');t.write(Path(__file__).read_text());s.camera=bpy.data.objects['Camera_01_Player_175cm'];s['Revision_v06']='Sectional forebody / tapered aft body and conformal structural root fillets.'
bpy.ops.wm.save_as_mainfile(filepath=str(DEST));print('SAVED_V06',len(modified),len(r['created']))
