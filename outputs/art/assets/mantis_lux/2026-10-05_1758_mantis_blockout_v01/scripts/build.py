"""Deterministic blockout. Factory-empty candidate only; no input assets are edited."""
import sys,time,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
reset();t0=time.monotonic()
P=mat('01 | Mantis violet',(.19,.09,.28),.55)
P2=mat('02 | Violet facets',(.29,.16,.39),.5)
D=mat('03 | Deep hull',(.035,.027,.055),.6)
G=mat('04 | Bronze mechanics',(.48,.30,.16),.7)
R=mat('05 | Reactor crimson',(.8,.012,.035),.2,3)
F=mat('06 | Interior graphite',(.10,.14,.18),.35)
W=mat('07 | Pale titanium',(.52,.60,.64),.35)
C=mat('08 | Flight cyan',(.015,.65,.85),.15,2)
A=mat('09 | Mission amber',(.9,.4,.035),.1,1)
T=mat('10 | Intelligence teal',(.03,.42,.30),.25)
# Hull silhouette traced by design landmarks from the supplied body_full reference.
right=[(0,600),(28,555),(55,485),(84,390),(122,300),(184,225),(245,178),(330,110),(455,5),(594,-140),(714,-275),(808,-420),(870,-455),(811,-357),(718,-305),(611,-290),(503,-308),(396,-346),(311,-404),(252,-492),(192,-527),(143,-551),(100,-583),(48,-600),(0,-600)]
outline=right+[(-x,y) for x,y in right[-2:0:-1]]
center=Vector((0,-35,0));N=len(outline)
# Piecewise radial closed shells, kept separate for cutaway/editing.
def surface_xy(r,i):
 x,y=outline[i];return (x*r,center.y+(y-center.y)*r)
def skin(id,rings,module,material,thickness):
 verts=[]
 for offset in [0,-thickness]:
  for r,z in rings:
   for i in range(N):
    x,y=surface_xy(r,i);verts.append((x,y,z+offset))
 nring=len(rings);side=nring*N;faces=[]
 for k in range(nring-1):
  for i in range(N):
   j=(i+1)%N;a=k*N+i;b=k*N+j;c=(k+1)*N+j;d=(k+1)*N+i
   faces.extend([(a,d,c,b),(side+b,side+c,side+d,side+a)])
 for k in [0,nring-1]:
  for i in range(N):
   j=(i+1)%N;a=k*N+i;b=k*N+j
   faces.append((a,b,side+b,side+a) if k==0 else (b,a,side+a,side+b))
 return mesh(id,verts,faces,material,module)
upper=skin('hull.upper',[(.002,142),(.24,142),(.50,122),(.76,70),(1,8)],'hull_upper',P,7)
lower=skin('hull.lower',[(.002,-74),(.24,-74),(.50,-63),(.76,-34),(1,8)],'hull_lower',D,6)
# Direct surface clipping: no Boolean caps can accidentally seal a mission portal.
def split_polygon(poly,axis,bound,keep_less):
 inside=[];outside=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  dp=(p[axis]-bound)*(1 if keep_less else -1);dq=(q[axis]-bound)*(1 if keep_less else -1)
  (inside if dp<=1e-7 else outside).append(p)
  if (dp< -1e-7 and dq>1e-7) or (dp>1e-7 and dq< -1e-7):
   point=p+(q-p)*(dp/(dp-dq));inside.append(point);outside.append(point)
 return inside,outside
def cut_surface(ob,lo,hi):
 result=[]
 for face in ob.data.polygons:
  pending=[ob.data.vertices[i].co.copy() for i in face.vertices]
  for axis,bound,less in [(0,hi[0],True),(0,lo[0],False),(1,hi[1],True),(1,lo[1],False),(2,hi[2],True),(2,lo[2],False)]:
   if len(pending)<3:break
   pending,out=split_polygon(pending,axis,bound,less)
   if len(out)>=3:result.append(out)
 verts=[];faces=[]
 for poly in result:
  start=len(verts);verts.extend(poly);faces.append(tuple(range(start,len(verts))))
 old=ob.data;data=bpy.data.meshes.new(ob.name+'.cut');data.from_pydata(verts,[],faces);data.update()
 for m in old.materials:data.materials.append(m)
 ob.data=data
for ob in [upper,lower]:
 for lo,hi in [((230,-560,-12),(370,-240,68)),((150,-285,-12),(390,-45,68)),((175,-45,-12),(365,35,68))]:cut_surface(ob,lo,hi)
def surface_height(x,y):
 bpy.context.view_layer.update()
 hit,loc,normal,index=upper.ray_cast(Vector((x,y,500)),Vector((0,0,-1)))
 if not hit:raise RuntimeError('No attachment hull at '+str((x,y)))
 return loc.z
# Broad armor panels follow the manta curvature; fine greebles intentionally deferred.
for ring_index,(ra,rb,za,zb) in enumerate([(.27,.49,142,126),(.53,.74,119,77),(.78,.96,66,17)]):
 for i in range(0,N,2):
  j=(i+2)%N
  # Reserve hull mouth/deck insertion envelope.
  midx=(outline[i][0]+outline[j][0])*(ra+rb)/4;midy=center.y+((outline[i][1]+outline[j][1])/2-center.y)*(ra+rb)/2
  if 215<midx<385 and -485<midy<-285:continue
  pts=[]
  for rr,idx,z in [(ra,i,za),(rb,i,zb),(rb,j,zb),(ra,j,za)]:
   x,y=surface_xy(rr,idx);pts.append(Vector((x,y,z+3)))
  avg=sum(pts,Vector())/4;pts=[tuple(avg+(v-avg)*.91) for v in pts]
  o=mesh('armor.%d.%02d'%(ring_index,i),pts,[(3,2,1,0)],P2 if i%4==0 else P,'hull_armor')
  m=o.modifiers.new('Plate thickness','SOLIDIFY');m.thickness=3
# Longitudinal bronze reinforced spine; segmented for future opening modules.
for idx,(y,w,l,z) in enumerate([(430,32,120,49),(275,50,140,98),(130,65,100,130),(-230,70,110,132),(-370,64,95,99),(-490,50,72,50)]):
 slope=(surface_height(0,y+l/2)-surface_height(0,y-l/2))/l
 tilt=math.atan(slope)
 z=max(surface_height(0,y),(surface_height(0,y+l/2)+surface_height(0,y-l/2))/2)+6
 o=box('spine.%02d'%idx,(0,y,z),(w,l,16),G,'hull_armor',bevel=5)
 o.rotation_euler.x=tilt
 inlay=box('spine.inlay.%02d'%idx,(0,y-9*math.sin(tilt),z+9*math.cos(tilt)),(w*.58,l*.85,6),P,'hull_armor',bevel=2);inlay.rotation_euler.x=tilt
# Original circular red feature sits above a separate interior energy chamber.
for id,ro,ri,z,h,ma in [('base',125,92,147,12,G),('housing',108,83,157,12,D),('outer_red',93,85,164,5,R),('inner_red',66,60,169,4,R),('iris',82,68,165,4,G)]:
 ring('dorsal_core.'+id,(0,-45,z),ro,ri,h,ma,'hull_armor')
cyl('dorsal_core.center',(0,-45,159),57,18,D,'hull_armor')
cyl('dorsal_core.eye',(0,-45,171),19,5,R,'hull_armor')
for i in range(12):
 angle=i*math.tau/12;o=box('dorsal_core.clamp.%02d'%i,(114*math.cos(angle),-45+114*math.sin(angle),157),(23,12,15),G,'hull_armor');o.rotation_euler.z=angle
# Original weapon mounts: four independent gimballed modules, not welded to hull.
for idx,(x,y,z,scale) in enumerate([(-422,-190,82,1.0),(422,-190,82,1.0),(-140,215,101,.72),(140,215,101,.72)]):
 z=surface_height(x,y)+9
 module='weapons';base=empty('weapon.%d.mount'%idx,(x,y,z),module);base['interface']='hull hardpoint; +Z yaw'
 cyl('weapon.%d.seat'%idx,(0,0,0),43*scale,14,G,module,base)
 yaw=empty('weapon.%d.yaw'%idx,(0,0,10),module,base);yaw['axis']='Z';yaw['range_deg']='-55,55'
 box('weapon.%d.pod'%idx,(0,0,10),(62*scale,85*scale,32*scale),P,module,yaw,7*scale)
 ring('weapon.%d.collar'%idx,(0,0,27*scale),22*scale,17*scale,6,G,module,yaw)
 cyl('weapon.%d.red_eye'%idx,(0,0,31*scale),10*scale,4,R,module,yaw)
 pitch=empty('weapon.%d.pitch'%idx,(0,-20*scale,15*scale),module,yaw);pitch['axis']='X';pitch['range_deg']='-10,25'
 recoil=empty('weapon.%d.recoil'%idx,(0,0,0),module,pitch);recoil['axis']='Y';recoil['range_m']='0,4'
 for s in [-1,1]:
  barrel=cyl('weapon.%d.barrel.%d'%(idx,s),(s*16*scale,-45*scale,0),6*scale,78*scale,D,module,recoil,16);barrel.rotation_euler.x=math.pi/2
  tip=ring('weapon.%d.muzzle.%d'%(idx,s),(s*16*scale,-86*scale,0),8*scale,4*scale,8*scale,G,module,recoil,16);tip.rotation_euler.x=math.pi/2
  socket=empty('weapon.%d.socket.%d'%(idx,s),(s*16*scale,-91*scale,0),module,recoil);socket['interface']='projectile origin / local -Y'
# Wing-edge sensory spines preserve the sharp swept outline.
for s in [-1,1]:
 for idx,(x,y,z) in enumerate([(75,355,81),(175,155,76),(510,-180,47),(655,-320,25)]):
  z=surface_height(s*x,y)-2
  verts=[(s*x-10,y-27,z),(s*x+10,y-27,z),(s*x+6,y+30,z),(s*x,y+45,z+52),(s*x-6,y+30,z)]
  mesh('fin.%d.%d'%(s,idx),verts,[(0,1,3),(1,2,3),(2,4,3),(4,0,3),(0,4,2,1)],P,'hull_armor')
# External deck and real continuous flying route. Coordinates in metres.
box('flight.external_deck',(300,-455,-16),(150,180,8),F,'flight',bevel=2)
for x in [229,371]:box('flight.deck_edge.'+str(x),(x,-455,-9),(3,180,3),G,'flight')
for y in range(-528,-374,22):box('flight.deck_dash.'+str(y),(300,y,-11.8),(2,10,.25),C,'flight')
label('sign.deck','01 / INGRESS',(300,-522,-11.6),9,W)
# Tunnel floor/roof/side walls. No door faces or fake black planes across the path.
box('flight.tunnel_floor',(300,-325,-14),(140,80,4),F,'flight')
box('flight.tunnel_roof',(300,-325,70),(144,80,4),D,'interior_roofs')
for s in [-1,1]:
 box('flight.tunnel_wall.'+str(s),(300+s*72,-325,28),(4,80,80),P,'flight')
 box('flight.portal_post.'+str(s),(300+s*75,-365,28),(10,10,86),G,'flight',bevel=2)
box('flight.portal_header',(300,-365,73),(160,10,10),G,'flight',bevel=2)
for x in [228,372]:box('flight.portal_light.'+str(x),(x,-371,28),(2,1,76),C,'flight')
# Sliding entrance doors stored open; child-local geometry and bounded travel.
for s in [-1,1]:
 p=empty('door.flight.slide.'+str(s),(300+s*106,-361,28),'mechanisms');p['motion']='slide X';p['closed_x']=300+s*35;p['open_x']=300+s*106;p['travel_m']=71
 box('door.flight.leaf.'+str(s),(0,0,0),(70,4,80),P,'mechanisms',p,1)
# Air-combat hall followed by a separate inner landing apron.
box('flight.arena_floor',(270,-165,-14),(240,240,4),F,'flight')
box('flight.arena_ceiling',(270,-165,70),(244,244,4),D,'interior_roofs')
for x in [148,392]:box('flight.arena_side.'+str(x),(x,-165,28),(4,244,80),P,'flight')
for x,w in [(190,80),(380,20)]:box('flight.arena_south.'+str(x),(x,-287,28),(w,4,80),P,'flight')
# Landing area x175..365/y-45..35, access gap along west wall is human-sized.
box('flight.landing_floor',(270,-5,-14),(190,80,4),F,'flight')
box('flight.landing_north',(270,37,28),(194,4,80),P,'flight')
box('flight.landing_east',(367,-5,28),(4,80,80),P,'flight')
for y,l in [(-29.5,31),(14.5,41)]:box('flight.landing_west.'+str(y),(173,y,28),(4,l,80),P,'flight')
box('flight.landing_door_lintel',(173,-10,32),(4,8,72),P,'flight')
box('flight.landing_roof',(270,-5,70),(194,84,4),D,'interior_roofs')
# Floor border lines and roof trusses; remove visual ambiguity about huge flying scale.
for i,y in enumerate([-245,-165,-85]):
 for x in [155,385]:box('flight.hall_strip.%d.%d'%(i,x),(x,y,-11.7),(2,65,.3),C,'flight')
 # Roof support is outside the 80m declared clear height.
 beam('flight.roof_truss.%d'%i,(150,y,75),(390,y,75),5,G,'interior_roofs')
label('sign.air','02 / AIR COMBAT',(270,-187,-11.5),14,W)
landing=empty('landing.platform.pivot',(270,-5,-12),'mechanisms');landing['motion']='future service lift local Z';landing['range_m']='-6,0';landing['default']='flush at floor'
box('landing.platform',(0,0,-1),(38,34,2),G,'mechanisms',landing)
ring('landing.pad_ring',(270,-5,-11.96),15,14.2,.04,C,'flight')
label('sign.landing','03 / LAND',(318,8,-11.5),7,W)
# Human route rooms: genuine wall openings, 8m corridors, 6m headroom.
def room(id,cx,cy,w,l,ma,open_sides=('E','W')):
 box(id+'.floor',(cx,cy,-13),(w,l,2),ma,'walk')
 box(id+'.roof',(cx,cy,-5),(w+1,l+1,2),D,'walk_roofs')
 for side in ['E','W']:
  x=cx+(w/2+.5)*(1 if side=='E' else -1)
  if side in open_sides:
   for sign in [-1,1]:box(id+'.wall.'+side+str(sign),(x,cy+sign*(l/4+2),-9),(1,l/2-4,6),W,'walk')
   box(id+'.lintel.'+side,(x,cy,-6.5),(1,8,1),W,'walk')
  else:box(id+'.wall.'+side,(x,cy,-9),(1,l,6),W,'walk')
 for side in [-1,1]:box(id+'.end.'+str(side),(cx,cy+side*(l/2+.5),-9),(w,1,6),W,'walk')
def corridor(id,x1,x2):
 box(id+'.floor',((x1+x2)/2,-10,-13),(x2-x1,8,2),F,'walk')
 for y in [-14.5,-5.5]:box(id+'.wall.'+str(y),((x1+x2)/2,y,-9),(x2-x1,1,6),W,'walk')
 box(id+'.roof',((x1+x2)/2,-10,-5),(x2-x1,10,2),D,'walk_roofs')
 box(id+'.stripe',((x1+x2)/2,-10,-11.97),(x2-x1,0.35,.04),A,'walk')
room('walk.intel',140,-10,30,24,T)
room('walk.security',95,-10,36,32,F)
corridor('walk.from_hangar',155,175);corridor('walk.to_security',113,125);corridor('walk.to_core',47,77)
for i,(x,y) in enumerate([(135,-18),(144,-18),(135,-2),(145,-2)]):
 box('intel.console.%d'%i,(x,y,-10.9),(2.5,1.2,2.2),D,'walk',bevel=.12)
 box('intel.screen.%d'%i,(x,y,-9.7),(2.2,.8,.15),C,'walk')
for i,(x,y) in enumerate([(95,-20),(102,-20),(91,1)]):box('security.cover.%d'%i,(x,y,-11.3),(3,2,1.4),G,'walk',bevel=.15)
for i,x in enumerate([160,119]):
 p=empty('door.human.%d.pivot'%i,(x,-14,-12),'mechanisms');p['motion']='slide Y';p['travel_m']=8
 box('door.human.%d.leaf'%i,(0,-4,2.5),(0.3,8,5),G,'mechanisms',p)
# Core chamber structure. Ring walkway has an east portal for mission approach.
cyl('core.floor',(0,-45,-14),64,4,F,'core',n=64)
for i in range(40):
 a=(i+.5)*math.tau/40
 # Leave a wide east opening y=-18..0 for human route.
 y=-45+64*math.sin(a)
 if -20<y<2 and math.cos(a)>0:continue
 x=64*math.cos(a);o=box('core.wall.%02d'%i,(x,y,21),(10.4,3,66),P,'core');o.rotation_euler.z=a+math.pi/2
ring('core.walkway',(0,-45,-11.97),52,42,.04,G,'core')
ring('core.guardline',(0,-45,-11.94),42,41.5,.02,A,'core')
# The reactor is suspended; machinery does not block the human ring path.
pivot=empty('core.rotor.pivot',(0,-45,23),'mechanisms');pivot['motion']='rotate Z';pivot['range_deg']='0,360'
for i,z in enumerate([-8,4,16]):ring('core.rotor.ring.%d'%i,(0,0,z),30,27,2.5,G,'mechanisms',pivot)
cyl('core.energy_column',(0,-45,23),13,50,R,'core',n=48)
for i in range(6):
 a=i*math.tau/6
 beam('core.strut.%d'%i,(35*math.cos(a),-45+35*math.sin(a),-12),(28*math.cos(a),-45+28*math.sin(a),55),2.5,D,'core')
# Flight and person scale references, geometry included only in reference export exclusion.
def aircraft(id,pos):
 x,y,z=pos
 outline=[(0,6),(1,2),(5.5,-4),(2.4,-3.1),(1.5,-6),(0,-5),(-1.5,-6),(-2.4,-3.1),(-5.5,-4),(-1,2)]
 verts=[(a,b,c) for c in [0,.9] for a,b in outline];n=len(outline)
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 p=mesh(id,verts,faces,W,'reference');p.location=pos
 box(id+'.canopy',(x,y,z+1),(1.0,4.0,.8),C,'reference',bevel=.3)
 return p
aircraft('reference.player',(270,-5,-11))
aircraft('reference.inbound',(300,-480,8))
aircraft('reference.flying',(265,-202,20))
for id,x,y in [('pilot',260,-9),('intel',140,-10),('guard',96,-9),('core',48,-10)]:
 cyl('person.'+id+'.body',(x,y,-11.3),.23,1.4,A,'reference',n=12)
 cyl('person.'+id+'.head',(x,y,-10.4),.18,.4,W,'reference',n=12)
# Presentation routes: these are explanatory overlays and never exported.
for i,(a,b) in enumerate([((300,-520,-11.5),(300,-382,-11.5)),((300,-350,-11.5),(300,-280,-11.5)),((300,-75,-11.5),(270,-30,-11.5))]):beam('guide.flight.%d'%i,a,b,.7,C,'presentation')
beam('guide.walk',(260,-10,-11.6),(50,-10,-11.6),.4,A,'presentation')
label('sign.intel','04 / INTEL',(140,-10,-11.5),2,W)
label('sign.security','05 / SECURITY',(95,-10,-11.5),2,W)
label('sign.core','06 / ENERGY CORE',(0,-85,-11.5),4,W)
lighting();sc=bpy.context.scene
cams={
 'hero':camera('CAM_01_EXTERIOR',(1550,-2050,1750),(0,0,0),2200),
 'top':camera('CAM_02_TOP',(0,-35,2400),(0,-35,0),2000),
 'rear':camera('CAM_03_REAR',(1500,-2300,750),(0,-35,20),2200),
 'cutaway':camera('CAM_04_MISSION',(720,-1100,1150),(145,-185,5),870),
 'entry':camera('CAM_05_ENTRY',(465,-650,180),(285,-300,15),420),
 'hangar':camera('CAM_06_HANGAR',(343,-245,24),(268,0,-5),None,24),
 'walk':camera('CAM_07_WALK',(215,-120,130),(113,-10,-10),255),
 'intel':camera('CAM_09_INTEL',(163,-10,-10.3),(137,-10,-10.3),None,24),
 'core':camera('CAM_08_CORE',(35,-83,8),(0,-45,15),None,25)
}
sc.camera=cams['hero'];sc.frame_start=1;sc.frame_end=120
# Default editor view opens at exterior camera. The upper-shell collections are togglable.
for area in bpy.context.screen.areas if bpy.context.screen else []:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=1800;area.spaces.active.clip_end=15000
bpy.context.view_layer.update()
manifest=[]
for o in bpy.data.objects:
 if o.get('module')=='construction':continue
 manifest.append({'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module','presentation'),'type':o.type,'parent':o.parent.name if o.parent else None,'location':list(o.location),'world_origin':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'interface':o.get('interface'),'motion':{k:o[k] for k in ['axis','motion','travel_m','range_m','range_deg','closed_x','open_x'] if k in o},'protected_next_stage':['existence','transform','parent','geometry','material']})
(RUN/'data/scene_manifest.json').write_text(json.dumps({'units':'metres','axes':'+Y tip, +Z up','objects':manifest},indent=2))
(RUN/'data/layout.json').write_text(json.dumps({'flight_route':[[300,-520,15],[300,-365,15],[300,-300,15],[270,-200,20],[270,-60,15],[270,-5,-9]],'walk_route':[[260,-10,-11],[160,-10,-11],[140,-10,-11],[119,-10,-11],[95,-10,-11],[65,-10,-11],[48,-10,-11]],'deck':[150,180],'arena':[240,240,80],'landing':[190,80],'player_length':12,'human_height':1.8,'non_playable':'remaining hull; no fake rooms'},indent=2))
save(RUN/'workfiles/mantis_blockout_review.blend')
(RUN/'data/build_stats.json').write_text(json.dumps({'seconds':time.monotonic()-t0,'objects':len(bpy.data.objects),'mesh_datablocks':len(bpy.data.meshes),'engine':sc.render.engine,'samples':sc.cycles.samples},indent=2))
print('BUILD_FINISHED',len(bpy.data.objects))
