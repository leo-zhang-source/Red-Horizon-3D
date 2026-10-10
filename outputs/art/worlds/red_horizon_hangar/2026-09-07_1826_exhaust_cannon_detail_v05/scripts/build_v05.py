import bpy,bmesh,ast,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
BATCH=Path(__file__).resolve().parents[1];ROOT=BATCH.parent
SOURCE=ROOT/'2026-09-07_1342_local_connections_v04/models/Red_Horizon_ARES07_Aircraft_v04.blend';DEST=BATCH/'models/Red_Horizon_ARES07_Aircraft_v05.blend'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene;A=bpy.data.collections['Aircraft'];P=bpy.data.collections['Props'];modified=set();removed=[]
metal=bpy.data.materials['Aircraft | load-bearing gunmetal'];edge=bpy.data.materials['Aircraft | worn machined rims'];black=bpy.data.materials['Aircraft | rubber seals and recesses'];gray=bpy.data.materials['Metal | aged graphite'];yellow=bpy.data.materials['Markings | faded safety ochre'];white=bpy.data.materials['Markings | aged ivory'];heat=bpy.data.materials['Damage | rusted copper']
F=[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
tree=ast.parse((ROOT/'2026-09-07_1342_local_connections_v04/scripts/build_v04.py').read_text())
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in ['fingerprint','mesh','box','beam','cyl']:exec(compile(ast.Module(body=[n],type_ignores=[]),'helpers','exec'))
oldnames=set(bpy.data.objects.keys());before={o.name:fingerprint(o) for o in s.objects};sourcehash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
# Annular lofts are closed meshes, with actual open bores rather than black discs.
def tube(n,cx,cz,rows,mat=metal,segments=24):
 vs=[]
 for y,ro,ri in rows:
  vs.extend([(cx+r*math.cos(i*math.tau/segments),y,cz+r*math.sin(i*math.tau/segments)) for r in [ro,ri] for i in range(segments)])
 fs=[];N=segments
 for k in range(len(rows)-1):
  a=k*2*N;b=a+2*N
  for i in range(N):
   j=(i+1)%N;fs.extend([(a+i,a+j,b+j,b+i),(a+N+i,b+N+i,b+N+j,a+N+j)])
 for k in [0,len(rows)-1]:
  a=k*2*N
  for i in range(N):j=(i+1)%N;fs.append((a+i,a+N+i,a+N+j,a+j))
 return mesh(n,vs,fs,mat,bevel=.002)
def sector(n,cx,cz,ya,yb,ra,rb,thickness,a0,a1,mat=metal):
 v=[]
 for yy,r in [(ya,ra),(yb,rb)]:
  for rr in [r,r-thickness]:
   for j in range(4):
    a=a0+(a1-a0)*j/3;v.append((cx+rr*math.cos(a),yy,cz+rr*math.sin(a)))
 fs=[]
 for j in range(3):fs += [(j,j+1,9+j,8+j),(4+j,12+j,13+j,5+j),(j,4+j,5+j,j+1),(8+j,9+j,13+j,12+j)]
 fs += [(0,8,12,4),(3,7,15,11)]
 return mesh(n,v,fs,mat,bevel=.0015)
def cut(o,cutter):
 bpy.context.view_layer.update();bpy.context.view_layer.objects.active=o
 for m in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=m.name)
 m=o.modifiers.new('Recessed exhaust chamber','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter;bpy.ops.object.modifier_apply(modifier=m.name);modified.add(o.name);bpy.data.objects.remove(cutter,do_unlink=True)
for side,label,suf in [(-1,'Port',''),(1,'Starboard','.001')]:
 cx=side*2.15;cz=2.03;code='Aircraft_'+label+'_Exhaust'
 # Hollow just the rear end of the old engine core; outside silhouette unchanged.
 cutter=cyl('Temporary_ExhaustCutter',(cx,4.89,cz),.603,1.30,black,(0,1,0))
 cut(bpy.data.objects['Aircraft_EngineCore'+suf],cutter)
 # The original aft 'bands' were solid capped cylinders too; turn them into
 # retaining rings so they do not obstruct the new internal chamber.
 for idx,y in [(3+(0 if side<0 else 5),4.35),(4+(0 if side<0 else 5),4.8)]:
  name='Aircraft_EngineBand'+f'.{idx:03d}';band=bpy.data.objects[name]
  tube(name,cx,cz,[(y-.065,.705,.603),(y+.065,.705,.603)],band.data.materials[0])
 # The former flat orange centre becomes a faceted centre cone inside the mouth.
 o=bpy.data.objects['Aircraft_ExhaustRecess'+suf]
 cyl(o.name,(cx,4.275,cz),.595,.06,black,(0,1,0))
 N=16;v=[]
 for y,r in [(4.31,.18),(4.50,.18),(4.77,.035)]:v.extend([(cx+r*math.cos(i*math.tau/N),y,cz+r*math.sin(i*math.tau/N)) for i in range(N)])
 fs=[tuple(range(N-1,-1,-1)),tuple(range(2*N,3*N))]+[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(2) for i in range(N)]
 mesh('Aircraft_ExhaustInner'+suf,v,fs,gray,bevel=.003)
 tube(code+'_ThroatLiner',cx,cz,[(4.30,.599,.395),(4.58,.599,.455),(4.86,.599,.548),(5.08,.599,.573)],gray)
 # Visible overlapping petals are fitted inside the liner, with a restrained
 # alternating oxidised finish. No glow or change to scene lighting.
 for j in range(12):
  a=j*math.tau/12+.012;b=(j+1)*math.tau/12-.012
  sector(code+f'_HeatPetal_{j+1:02d}',cx,cz,4.60,5.067,.451,.573,.013,a,b,heat if j%4==0 else metal)
 # Radial flame-holder supports connect the central hub to the throat wall.
 for j in range(8):
  a=j*math.tau/8
  beam(code+f'_HubSupport_{j+1:02d}',(cx+.165*math.cos(a),4.43,cz+.165*math.sin(a)),(cx+.428*math.cos(a+.13),4.44,cz+.428*math.sin(a+.13)),.038,metal)
 tube(code+'_HubRetainer',cx,cz,[(4.425,.205,.177),(4.46,.205,.177)],edge,16)
 tube(code+'_ThroatBand',cx,cz,[(4.82,.541,.524),(4.845,.550,.530)],heat)
 for j in range(12):
  a=(j+.5)*math.tau/12
  cyl(code+f'_RimFastener_{j+1:02d}',(cx+.679*math.cos(a),5.112,cz+.679*math.sin(a)),.024,.021,edge,(0,1,0))
 # Cannon body stays within the original longitudinal limits, with a recessed bore.
 gx=side*1.43;gz=1.62;code='Aircraft_'+label+'_Cannon'
 tube('Aircraft_GunBarrel'+suf,gx,gz,[(-4.05,.09,.052),(-3.70,.09,.052),(-2.30,.09,.052)],metal,16)
 cyl(code+'_BoreBack',(gx,-3.69,gz),.052,.018,black,(0,1,0))
 tube(code+'_MuzzleWearRing',gx,gz,[(-4.05,.094,.055),(-3.975,.094,.055)],edge,16)
 # Slotted sleeve is held by end collars; it does not float around the barrel.
 for y in [-3.88,-3.04]:tube(code+'_SleeveCollar_'+str(y),gx,gz,[(y-.035,.108,.088),(y+.035,.108,.088)],gray,16)
 for j in range(8):
  a=j*math.tau/8+.08;b=(j+1)*math.tau/8-.08
  sector(code+f'_CoolingSleeve_{j+1:02d}',gx,gz,-3.88,-3.04,.103,.103,.010,a,b,gray)
 tube(code+'_ReceiverSocket',gx,gz,[(-2.47,.125,.088),(-2.26,.125,.088)],metal,16)
 tube(code+'_ReceiverLockRing',gx,gz,[(-2.41,.136,.122),(-2.36,.136,.122)],edge,16)
 # Machined service plate and captive fasteners stay on the existing receiver.
 box(code+'_ReceiverAccess',(side*1.612,-1.63,1.67),(.018,.77,.20),metal)
 for j,y in enumerate([-1.94,-1.32]):cyl(code+f'_ReceiverScrew_{j}',(side*1.629,y,1.67),.021,.023,edge,(1,0,0))
 for j in range(3):box(code+f'_ServiceWitnessMark_{j}',(side*1.624,-1.77+j*.12,1.697),(.006,.042,.08),yellow,bevel=.001)
# Mirror new detail meshes in world space so paired angular parts and supports
# have identical fit and opposite handedness, including material placement.
bpy.context.view_layer.update()
for name in sorted(set(bpy.data.objects.keys())-oldnames):
 if not name.startswith('Aircraft_Port_'):continue
 a=bpy.data.objects[name];b=bpy.data.objects.get(name.replace('Aircraft_Port_','Aircraft_Starboard_'))
 if not b or a.type!='MESH':continue
 me=a.data.copy();me.name=b.name+'_Mesh'
 for v in me.vertices:
  w=a.matrix_world@v.co;v.co=(-w.x,w.y,w.z)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 b.data=me;b.matrix_world=Matrix.Identity(4)
bpy.context.view_layer.update()
violations=[n for n,v in before.items() if n not in modified and fingerprint(bpy.data.objects[n])!=v];assert not violations,violations
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==sourcehash
jobs=[('01_Exhaust_Close',(-3.9,8.4,2.85),(-2.15,4.65,2.04),48),('02_Cannon_Close',(4.2,-5.4,1.95),(1.43,-2.8,1.65),48),('03_Rear_Pair',(0,10.6,3.25),(0,2.5,2.75),32)]
for key,loc,target,lens in jobs:
 d=bpy.data.cameras.new('Camera_v05_'+key);o=bpy.data.objects.new(d.name,d);bpy.data.collections['Cameras'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
r=dict(source=str(SOURCE),source_sha256=sourcehash,output=str(DEST),modified=sorted(modified),created=sorted(set(bpy.data.objects.keys())-oldnames),protected_count=len(before)-len(modified),protected_violations=violations,jobs=jobs)
(BATCH/'data/change_manifest.json').write_text(json.dumps(r,indent=2));t=bpy.data.texts.new('build_v05.py');t.write(Path(__file__).read_text());s['Revision_v05']='Recessed twin exhaust throats and hollow cannon barrels; cosmetic game asset details only.'
s.frame_set(1);s.camera=bpy.data.objects['Camera_01_Player_175cm'];bpy.ops.wm.save_as_mainfile(filepath=str(DEST));print('SAVED_V05',len(modified),len(r['created']),flush=True)
