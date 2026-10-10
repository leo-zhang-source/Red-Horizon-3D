"""Rebuild authorized modules in a copy of the reviewed source; deterministic reset by reopen."""
import sys,time,json,math,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from shell_geometry import skin,cut_surface,outline,N,center,surface_xy
start=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_blockout_v01.blend'))
snapshot=json.loads((RUN/'data/source_scene_snapshot.json').read_text());keep=set(snapshot)
for o in list(bpy.data.objects):
 if o.name not in keep:bpy.data.objects.remove(o,do_unlink=True)
for o in bpy.data.objects:
 if not o.parent:o.location*=1.5;o.scale*=1.5
P,P2,D,G,R,F,W,C,A,T=[bpy.data.materials[n] for n in ['01 | Mantis violet','02 | Violet facets','03 | Deep hull','04 | Bronze mechanics','05 | Reactor crimson','06 | Interior graphite','07 | Pale titanium','08 | Flight cyan','09 | Mission amber','10 | Intelligence teal']]
# Reconstruct uncut skins, closing the rejected old wing entry before placing the front aperture.
upper=skin('hull.upper',[(.002,142),(.24,142),(.50,122),(.76,70),(1,8)],'hull_upper',P,7)
lower=skin('hull.lower',[(.002,-74),(.24,-74),(.50,-63),(.76,-34),(1,8)],'hull_lower',D,6)
for ob in [upper,lower]:
 for v in ob.data.vertices:v.co*=1.5
 for lo,hi in [((160,-910,-18),(200,-610,6)),((40,-620,-18),(320,-330,72)),((70,-330,-18),(290,-230,72)),((-69,-910,-40),(69,-825,102))]:cut_surface(ob,lo,hi)
# Restore the few broad armor plates omitted for the rejected v01 side portal.
for ri,(ra,rb,za,zb) in enumerate([(.27,.49,142,126),(.53,.74,119,77),(.78,.96,66,17)]):
 for i in range(0,N,2):
  name='armor.%d.%02d'%(ri,i)
  if name in bpy.data.objects:continue
  j=(i+2)%N;pts=[]
  for rr,idx,z in [(ra,i,za),(rb,i,zb),(rb,j,zb),(ra,j,za)]:
   x,y=surface_xy(rr,idx);pts.append(Vector((x,y,z+3)))
  avg=sum(pts,Vector())/4;pts=[tuple((avg+(v-avg)*.91)*1.5) for v in pts]
  o=mesh(name,pts,[(3,2,1,0)],P2 if i%4==0 else P,'hull_armor');m=o.modifiers.new('Plate thickness','SOLIDIFY');m.thickness=4.5
floor=-18.0
# Frontal inlet: a compact beveled frame embedded in the prow, not a freestanding garage.
def oct_outline(w,h,c):
 return [(-w/2+c,-h/2),(w/2-c,-h/2),(w/2,-h/2+c),(w/2,h/2-c),(w/2-c,h/2),(-w/2+c,h/2),(-w/2,h/2-c),(-w/2,-h/2+c)]
def portal_frame():
 outer=oct_outline(60,40,7);inner=oct_outline(40,24,0.15);verts=[]
 for y,poly in [(-810,outer),(-810,inner),(-798,outer),(-798,inner)]:
  verts.extend((180+x,y,-6+z) for x,z in poly)
 faces=[]
 for i in range(8):
  j=(i+1)%8;faces.extend([(i,j,8+j,8+i),(i,16+i,16+j,j),(8+j,24+j,24+i,8+i),(16+i,24+i,24+j,16+j)])
 o=mesh('entry.frame',verts,faces,G,'flight');bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
portal_frame()
# Compact sloping armor cheeks tie the frame into the hull shoulder.
for s in [-1,1]:
 x=180+s*31
 v=[(x,-812,-18),(x,-812,14),(180+s*48,-748,43),(180+s*40,-748,-18),(180+s*23,-798,-18),(180+s*23,-798,12),(180+s*39,-748,37),(180+s*33,-748,-18)]
 mesh('entry.armored_cheek.'+str(s),v,[(0,1,2,3),(4,7,6,5),(1,5,6,2),(0,3,7,4),(0,4,5,1),(3,2,6,7)],P,'flight')
 box('entry.light.'+str(s),(180+s*20.9,-810.3,-6),(1,1,20),C,'flight')
# Floor module is only 40m wide, enough for three 11m-span reference craft.
box('entry.deck',(180,-850,-20),(40,80,4),F,'flight',bevel=.5)
for x in [160.8,199.2]:box('entry.deck_edge.'+str(x),(x,-850,-17.7),(.5,80,.4),G,'flight')
for y in range(-880,-810,12):box('entry.dash.'+str(y),(180,y,-17.94),(.5,5,.08),C,'flight')
box('entry.floor',(180,-712.5,-20),(40,185,4),F,'flight')
for x in [159,201]:box('entry.wall.'+str(x),(x,-712.5,-6),(2,185,24),D,'flight')
box('entry.roof',(180,-712.5,7),(42,185,2),P,'interior_roofs')
for s in [-1,1]:
 p=empty('entry.door.slide.'+str(s),(180+s*30.5,-802,-6),'mechanisms');p['motion']='slide X';p['travel_m']=20.5;p['closed_x']=180+s*10;p['open_x']=180+s*30.5
 box('entry.door.leaf.'+str(s),(0,0,0),(20,1.8,24),D,'mechanisms',p,.5)
# Fly-through gallery opens into a large air-combat volume.
box('flight.arena_floor',(180,-475,-20),(280,290,4),F,'flight')
box('flight.arena_roof',(180,-475,74),(284,294,4),D,'interior_roofs')
for x in [38,322]:box('flight.arena_side.'+str(x),(x,-475,27),(4,294,90),P,'flight')
for x,w in [(100,120),(260,120)]:box('flight.arena_front.'+str(x),(x,-622,27),(w,4,90),P,'flight')
for x in [55,305]:box('flight.landing_shoulder.'+str(x),(x,-331,27),(30,4,90),P,'flight')
box('flight.landing_floor',(180,-280,-20),(220,100,4),F,'flight')
box('flight.landing_back',(180,-228,27),(224,4,90),P,'flight')
box('flight.landing_east',(292,-280,27),(4,100,90),P,'flight')
for y in [-308,-252]:box('flight.landing_west.'+str(y),(68,y,27),(4,44,90),P,'flight')
box('flight.landing_exit_header',(68,-280,32),(4,12,80),P,'flight')
box('flight.landing_roof',(180,-280,74),(224,104,4),D,'interior_roofs')
# Roof posts kept outside flight clearance; ground features establish gigantic scale.
for i,y in enumerate([-580,-500,-420,-350]):
 for x in [45,315]:box('flight.floor_light.%d.%d'%(i,x),(x,y,-17.95),(1.5,50,.05),C,'flight')
 beam('flight.truss.%d'%i,(42,y,77),(318,y,77),4,G,'interior_roofs')
landing=empty('landing.platform.pivot',(180,-280,floor),'mechanisms');landing['motion']='future vertical lift';landing['range_m']='-6,0'
box('landing.platform',(0,0,-1),(36,32,2),G,'mechanisms',landing)
ring('landing.pad_ring',(180,-280,-17.96),14,13.4,.04,C,'flight')
# Room data is explicit and exported as a mission graph; units are metres.
rooms=[
 {'id':'r01','name':'BOARDING CONTROL','kind':'transition','center':[20,-280],'size':[50,50],'height':8,'doors':{'E':[-280],'W':[-280]}},
 {'id':'r02','name':'CARGO AMBUSH','kind':'combat','center':[-110,-280],'size':[120,90],'height':12,'doors':{'E':[-280],'W':[-280]}},
 {'id':'r03','name':'DRONE FOUNDRY','kind':'combat','center':[-290,-280],'size':[100,100],'height':12,'doors':{'E':[-280],'W':[-280],'N':[-290]}},
 {'id':'r04','name':'TRANSIT HUB','kind':'hub','center':[-290,-140],'size':[70,60],'height':10,'doors':{'E':[-140],'W':[-140],'N':[-290],'S':[-290]}},
 {'id':'r05','name':'INTEL ARCHIVE','kind':'intel','center':[-150,-140],'size':[70,60],'height':8,'doors':{'W':[-140],'N':[-150]}},
 {'id':'r06','name':'REACTOR GUARD','kind':'combat','center':[-150,-55],'size':[70,60],'height':12,'doors':{'S':[-150],'E':[-55],'N':[-150]}},
 {'id':'r07','name':'GENERATOR HALL','kind':'combat','center':[-450,-280],'size':[90,90],'height':12,'doors':{'E':[-280],'N':[-450]}},
 {'id':'r08','name':'COOLANT WORKS','kind':'combat','center':[-450,-140],'size':[90,80],'height':12,'doors':{'S':[-450],'E':[-140]}},
 {'id':'r09','name':'DATA VAULT','kind':'intel','center':[-290,15],'size':[70,50],'height':8,'doors':{'S':[-290],'E':[15]}}
]
# Edges travel between actual door openings; two independent loops and alternate objectives.
links=[('landing','r01',[(70,-280),(45,-280)]),('r01','r02',[(-5,-280),(-50,-280)]),('r02','r03',[(-170,-280),(-240,-280)]),('r03','r04',[(-290,-230),(-290,-170)]),('r04','r05',[(-255,-140),(-185,-140)]),('r05','r06',[(-150,-110),(-150,-85)]),('r06','core',[(-115,-55),(-72,-55)]),('r03','r07',[(-340,-280),(-405,-280)]),('r07','r08',[(-450,-235),(-450,-180)]),('r08','r04',[(-405,-140),(-325,-140)]),('r04','r09',[(-290,-110),(-290,-10)]),('r09','r06',[(-255,15),(-150,15),(-150,-25)])]
for rec in rooms:
 id=rec['id'];cx,cy=rec['center'];w,l=rec['size'];h=rec['height'];module='map_'+id;rec['module']=module
 ma=T if rec['kind']=='intel' else F
 floor_ob=box(id+'.floor',(cx,cy,-19),(w,l,2),ma,module);floor_ob['zone_name']=rec['name'];floor_ob['zone_kind']=rec['kind']
 box(id+'.roof',(cx,cy,floor+h+1),(w+2,l+2,2),D,'map_roofs')
 for side,constant,lo,hi in [('E',cx+w/2+.5,cy-l/2,cy+l/2),('W',cx-w/2-.5,cy-l/2,cy+l/2),('N',cy+l/2+.5,cx-w/2,cx+w/2),('S',cy-l/2-.5,cx-w/2,cx+w/2)]:
  gaps=sorted(rec['doors'].get(side,[]));segments=[];last=lo
  for g in gaps:segments.append((last,g-6));last=g+6
  segments.append((last,hi))
  for n,(a,b) in enumerate(segments):
   if b<=a:continue
   pos=(constant,(a+b)/2,floor+h/2) if side in ['E','W'] else ((a+b)/2,constant,floor+h/2)
   size=(1,b-a,h) if side in ['E','W'] else (b-a,1,h)
   box(id+'.wall.'+side+str(n),pos,size,W,module)
  for n,g in enumerate(gaps):
   pos=(constant,g,floor+(h+6)/2) if side in ['E','W'] else (g,constant,floor+(h+6)/2)
   size=(1,12,h-6) if side in ['E','W'] else (12,1,h-6)
   if h>6:box(id+'.header.'+side+str(n),pos,size,G,module)
 # Clear center cross-lanes; furnishings sit in quadrants, never across mandatory door routes.
 for j,(sx,sy) in enumerate([(-1,-1),(-1,1),(1,-1),(1,1)]):
  x=cx+sx*w*.27;y=cy+sy*l*.27
  if id=='r02':
   box(id+'.cargo.'+str(j),(x,y,floor+2.5),(13,17,5),G,module,bevel=.5)
   box(id+'.cargo_cap.'+str(j),(x,y,floor+5.1),(12,16,.2),P,module)
  elif id=='r03':
   cyl(id+'.assembly.'+str(j),(x,y,floor+1),9,2,D,module);ring(id+'.assembly_rim.'+str(j),(x,y,floor+2.1),9,8,.2,A,module)
   beam(id+'.gantry.'+str(j),(x-8,y+7,floor),(x-8,y+7,floor+9),1.5,G,module)
   beam(id+'.arm.'+str(j),(x-8,y+7,floor+8),(x,y,floor+5),1,P,module)
  elif id=='r07':
   cyl(id+'.generator.'+str(j),(x,y,floor+4),6,8,G,module)
   ring(id+'.power_ring.'+str(j),(x,y,floor+6.5),6.3,5.8,.4,R,module)
  elif id=='r08':
   box(id+'.coolant_vat.'+str(j),(x,y,floor+2),(12,14,4),D,module,bevel=.6)
   box(id+'.coolant_top.'+str(j),(x,y,floor+4.1),(10,12,.2),T,module)
  elif rec['kind']=='intel':
   box(id+'.data_bank.'+str(j),(x,y,floor+1.8),(4,5,3.6),D,module,bevel=.15)
   box(id+'.terminal.'+str(j),(x,y,floor+3.7),(3.5,4.5,.2),C,module)
  elif id=='r06':
   box(id+'.barricade.'+str(j),(x,y,floor+.8),(8,3,1.6),G,module,bevel=.1)
  else:box(id+'.cover.'+str(j),(x,y,floor+.7),(3,3,1.4),G,module,bevel=.1)
 # Thin corner floor coding; annotation text is kept out of GLB.
 for x in [cx-w/2+1,cx+w/2-1]:box(id+'.edge.'+str(x),(x,cy,-17.98),(.4,l-2,.02),C if rec['kind']=='intel' else A,module)
 label('label.'+id,rec['name'],(cx,cy+8,-17.85),min(4,w/18),W)
# Corridor floors and walls, with a wall-free 12m turning square at every elbow.
for idx,(a,b,points) in enumerate(links):
 module='map_links'
 for j,(p,q) in enumerate(zip(points,points[1:])):
  px,py=p;qx,qy=q;hor=py==qy;length=abs(qx-px)+abs(qy-py);mx=(px+qx)/2;my=(py+qy)/2
  box('link.%d.%d.floor'%(idx,j),(mx,my,-19),(length if hor else 12,12 if hor else length,2),F,module)
  box('link.%d.%d.roof'%(idx,j),(mx,my,-9),(length if hor else 14,14 if hor else length,2),D,'map_roofs')
  trim_start=6 if j>0 else 0;trim_end=6 if j<len(points)-2 else 0
  u=Vector((qx-px,qy-py)).normalized();wa=Vector((px,py))+u*trim_start;wb=Vector((qx,qy))-u*trim_end;mid=(wa+wb)/2;wl=(wb-wa).length
  for s in [-1,1]:
   pos=(mid.x,mid.y+s*6.5,-14) if hor else (mid.x+s*6.5,mid.y,-14)
   box('link.%d.%d.wall.%d'%(idx,j,s),pos,(wl,1,8) if hor else (1,wl,8),W,module)
  beam('guide.link.%d.%d'%(idx,j),(px,py,-17.88),(qx,qy,-17.88),.35,A,'presentation')
 for j,p in enumerate(points[1:-1]):box('link.%d.turn.%d'%(idx,j),(p[0],p[1],-19),(12,12,2),F,module)
# Core vessel retains original geometry at authorized scale, new west portal connects the expanded mission.
for i in range(64):
 a=(i+.5)*math.tau/64;x=96*math.cos(a);y=-67.5+96*math.sin(a)
 if x<0 and -68<y<-42:continue
 o=box('core.wall.v02.%02d'%i,(x,y,31.5),(9.5,4.5,99),P,'core');o.rotation_euler.z=a+math.pi/2
# Large front-facing laser restores the feature visible in the original source.
base=empty('laser.mount',(0,-650,30),'laser');base['interface']='central front, local -Y emission'
recoil=empty('laser.recoil',(0,0,0),'laser',base);recoil['axis']='Y';recoil['range_m']='0,12'
def laser_cyl(id,y,r,l,ma):
 o=cyl(id,(0,y,0),r,l,ma,'laser',recoil,48);o.rotation_euler.x=math.pi/2;return o
def laser_ring(id,y,ro,ri,l,ma):
 o=ring(id,(0,y,0),ro,ri,l,ma,'laser',recoil,64);o.rotation_euler.x=math.pi/2;return o
laser_cyl('laser.breech',-25,70,90,P)
laser_cyl('laser.barrel',-115,49,140,D)
for i,y in enumerate([-55,-100,-145]):laser_ring('laser.cooling_collar.'+str(i),y,57,49,10,G)
laser_ring('laser.muzzle_armor',-200,65,45,38,G)
laser_ring('laser.outer_focus',-218,49,42,5,R)
laser_cyl('laser.emitter',-222,40,3,D)
laser_cyl('laser.red_core',-224,24,3,R)
laser_ring('laser.inner_focus',-225,35,30,3,R)
for i in range(8):
 a=i*math.tau/8
 box('laser.cooling_rail.'+str(i),(53*math.cos(a),-125,53*math.sin(a)),(6,125,6),P,'laser',recoil,1)
socket=empty('laser.muzzle_socket',(0,-228,0),'laser',recoil);socket['interface']='laser ray origin; local -Y'
focus=empty('laser.focus_pivot',(0,-215,0),'laser',recoil);focus['axis']='Y';focus['range_deg']='0,360'
# Focus geometry belongs to its actual animation pivot, preserving world placement.
bpy.context.view_layer.update()
for name in ['laser.outer_focus','laser.inner_focus']:
 ob=bpy.data.objects[name];world=ob.matrix_world.copy();ob.parent=focus;ob.matrix_world=world
# Tapered paired shields are explicit independent future armor parts.
for s in [-1,1]:
 p=empty('laser.shroud.hinge.'+str(s),(s*68,-20,0),'laser',base);p['axis']='Y';p['range_deg']='0,15'
 box('laser.shroud.'+str(s),(s*8,-40,14),(18,120,60),P,'laser',p,8)
# Player length/span remain fixed despite 1.5x mothership scale.
def plane(id,pos):
 shape=[(0,6),(1,2),(5.5,-4),(2.4,-3.1),(1.5,-6),(0,-5),(-1.5,-6),(-2.4,-3.1),(-5.5,-4),(-1,2)]
 verts=[(a,b,c) for c in [0,.9] for a,b in shape];n=len(shape);faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 o=mesh(id,verts,faces,W,'reference');o.location=pos
 box(id+'.canopy',(pos[0],pos[1],pos[2]+1),(1,4,.8),C,'reference',bevel=.25)
plane('reference.player',(180,-280,-17))
for i,x in enumerate([168,180,192]):plane('reference.parallel.'+str(i),(x,-857,-10))
plane('reference.airborne',(180,-510,0))
for i,rec in enumerate(rooms):
 cx,cy=rec['center'];x=cx+8;y=cy+6
 cyl('person.%d.body'%i,(x,y,-17.3),.23,1.4,A,'reference',n=12);cyl('person.%d.head'%i,(x,y,-16.4),.18,.4,W,'reference',n=12)
label('label.air','AIR COMBAT',(180,-475,-17.8),13,W)
label('label.land','LAND / DISEMBARK',(180,-251,-17.8),8,W)
label('label.core','ENERGY CORE',(0,-95,-17.8),7,W)
# Persistent cameras and lights for reproducible review.
lighting();sc=bpy.context.scene;sc.cycles.samples=16;sc.render.resolution_x=1600;sc.render.resolution_y=1100
camera('CAM_rear',(2100,2900,1500),(0,0,25),3150)
cams=[('hero',(2200,-3300,2100),(0,-30,15),3150,45),('front',(0,-3000,450),(0,-210,25),2950,45),('top',(0,-20,3200),(0,-20,0),2950,45),('entry',(315,-1070,70),(145,-797,-2),380,45),('laser',(-245,-1090,165),(0,-770,30),400,45),('mission',(950,-1400,1250),(-140,-400,0),1350,45),('maps',(-225,-180,1100),(-225,-180,-18),830,45),('cargo',(-110,-315,-16.3),(-90,-270,-16.3),None,24),('hangar',(270,-560,8),(180,-275,-8),None,26)]
for id,loc,target,ortho,lens in cams:camera('CAM_'+id,loc,target,ortho,lens)
sc.camera=bpy.data.objects['CAM_hero'];sc.frame_start=1;sc.frame_end=120
bpy.context.view_layer.update();manifest=[]
for o in bpy.data.objects:
 manifest.append({'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module','presentation'),'type':o.type,'parent':o.parent.name if o.parent else None,'world_origin':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'motion':{k:o[k] for k in ['axis','motion','travel_m','range_m','range_deg','interface'] if k in o}})
(RUN/'data/scene_manifest.json').write_text(json.dumps({'units':'metres','front':'-Y','objects':manifest},indent=2))
plan={'rooms':rooms,'links':[{'from':a,'to':b,'points':pts} for a,b,pts in links],'floor_z':floor,'flight_route':[[180,-895,-4],[180,-805,-4],[180,-630,-4],[180,-500,8],[180,-350,8],[180,-280,-15]],'main_route':['landing','r01','r02','r03','r04','r05','r06','core'],'width':12,'zone_floor_area':sum(r['size'][0]*r['size'][1] for r in rooms)}
(RUN/'data/map_plan.json').write_text(json.dumps(plan,indent=2))
save_start=time.monotonic();save(RUN/'workfiles/mantis_v02_candidate.blend')
(RUN/'data/build_stats.json').write_text(json.dumps({'build_seconds':save_start-start,'save_seconds':time.monotonic()-save_start,'objects':len(bpy.data.objects),'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'version':bpy.app.version_string},indent=2))
print('V02_BUILD_COMPLETE',len(bpy.data.objects),plan['zone_floor_area'])
