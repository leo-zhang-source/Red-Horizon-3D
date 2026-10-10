import sys,time,json,math,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from shell_geometry import cut_surface
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
start=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_v02.blend'))
protected=json.loads((RUN/'data/protected_scene.json').read_text())
for o in list(bpy.data.objects):
 if o.name not in protected and o.type!='LIGHT' and not o.name.startswith('reference.'):bpy.data.objects.remove(o,do_unlink=True)
P,P2,D,G,R,F,W,C,A,T=[bpy.data.materials[n] for n in ['01 | Mantis violet','02 | Violet facets','03 | Deep hull','04 | Bronze mechanics','05 | Reactor crimson','06 | Interior graphite','07 | Pale titanium','08 | Flight cyan','09 | Mission amber','10 | Intelligence teal']]
# All added objects belong to distinct modules. Existing geometry is not edited.
def normals(o):
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();return o
def prism(id,poly,z0,z1,ma,module):
 n=len(poly);vs=[(x,y,z) for z in [z0,z1] for x,y in poly];faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return normals(mesh(id,vs,faces,ma,module))
def pipe(id,points,r,ma,module='systems',n=12):
 for k,(a,b) in enumerate(zip(points,points[1:])):
  a,b=Vector(a),Vector(b);o=cyl(id+'.%02d'%k,(a+b)/2,r,(b-a).length,ma,module,n=n);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
def rail(id,a,b,z,module):
 beam(id+'.top',(*a,z+1.1),(*b,z+1.1),.13,G,module);beam(id+'.mid',(*a,z+.55),(*b,z+.55),.07,W,module)
 d=Vector(b)-Vector(a)
 for j in range(max(2,int(d.length/4)+1)):
  t=j/max(1,int(d.length/4));p=Vector(a)+d*min(t,1);beam(id+'.post.%d'%j,(*p,z),(*p,z+1.1),.1,G,module)
def portal(id,xy,z,axis,width=12,height=6,module='bulkheads'):
 x,y=xy
 # Faceted double door collar with a clear rectangular center.
 for s in [-1,1]:
  pos=(x+s*(width/2+.45),y,z+height/2) if axis=='Y' else (x,y+s*(width/2+.45),z+height/2)
  size=(.9,1.2,height) if axis=='Y' else (1.2,.9,height)
  box(id+'.jamb.'+str(s),pos,size,G,module,bevel=.18)
  light=(pos[0],pos[1]-.65,pos[2]) if axis=='Y' else (pos[0]-.65,pos[1],pos[2]);box(id+'.seal.'+str(s),light,(.12,.12,height-.7),C,module)
 box(id+'.lintel',(x,y,z+height+.45),(width+1.8,1.2,.9) if axis=='Y' else (1.2,width+1.8,.9),P,module,bevel=.2)
def wall(id,axis,c,lo,hi,z,h,doors,module,ma=W):
 last=lo
 for i,g in enumerate(sorted(doors)+[hi+6]):
  end=min(hi,g-6)
  if end>last:
   pos=(c,(last+end)/2,z+h/2) if axis=='X' else ((last+end)/2,c,z+h/2)
   dims=(1,end-last,h) if axis=='X' else (end-last,1,h);box(id+'.%d'%i,pos,dims,ma,module,bevel=.12)
  if g<=hi:
   pos=(c,g,z+(h+6)/2) if axis=='X' else (g,c,z+(h+6)/2)
   if h>6:box(id+'.head.%d'%i,pos,(1,12,h-6) if axis=='X' else (12,1,h-6),P,module)
  last=g+6
# Shared pressure vessel floor/roof with chamfered outer wing corner.
footprint=[(-515,-340),(65,-340),(65,-220),(-105,-220),(-105,60),(-385,60),(-515,-70)]
prism('structure.pressure_belly',footprint,-45,-42,D,'structure_base')
prism('structure.pressure_crown',footprint,16,18,P,'structure_roof')
# Main deck plates have real stair/atrium openings; old exterior is never Boolean-modified.
for level,z in [('lower',-34),('main',-18),('upper',-2)]:
 o=prism('structure.deck.'+level,footprint,z-3,z-1,F,'deck_structure_'+level)
 if level!='lower':cut_surface(o,(-318,-163,z-5),(-262,-117,z+1))
 if level=='main':cut_surface(o,(-400,-288,z-5),(-345,-272,z+1))
# Pressure walls partition the hangar and core access from engineering spaces.
# Build segments around actual portal rectangles, not decorative doors over solid walls.
def pressure_wall(id,axis,c,lo,hi,openings):
 zs=sorted(set([-42,16]+[v for _,_,z0,z1 in openings for v in [z0,z1]]))
 for k,(z0,z1) in enumerate(zip(zs,zs[1:])):
  gaps=[(cy-w/2,cy+w/2) for cy,w,a,b in openings if a<=z0 and z1<=b];last=lo
  for j,(a,b) in enumerate(sorted(gaps)+[(hi,hi)]):
   if a>last:
    pos=(c,(last+a)/2,(z0+z1)/2) if axis=='X' else ((last+a)/2,c,(z0+z1)/2)
    box(id+'.%d.%d'%(k,j),pos,(2,a-last,z1-z0) if axis=='X' else (a-last,2,z1-z0),D,'pressure_walls')
   last=b
pressure_wall('pressure.east_dock','X',65,-340,-220,[(-280,12,-18,-12)])
pressure_wall('pressure.east_core','X',-105,-220,60,[(-55,12,-2,4)])
pressure_wall('pressure.south','Y',-340,-515,65,[])
pressure_wall('pressure.lobe_north','Y',-220,-105,65,[])
pressure_wall('pressure.north','Y',60,-385,-105,[])
pressure_wall('pressure.west','X',-515,-340,-70,[])
beam('pressure.chamfer',(-515,-70,-13),(-385,60,-13),2,D,'pressure_walls')
# Full height sloped-in-plan chamfer wall.
v=[(-515,-70,-42),(-385,60,-42),(-385,60,16),(-515,-70,16)]
o=mesh('pressure.chamfer_panel',v,[(0,1,2,3)],D,'pressure_walls');m=o.modifiers.new('pressure thickness','SOLIDIFY');m.thickness=2
# Keel/ribs anchored on measured lower hull. Footings stay inside the original shell.
lo=bpy.data.objects['hull.lower'];hulltree=BVHTree.FromPolygons([lo.matrix_world@v.co for v in lo.data.vertices],[list(p.vertices) for p in lo.data.polygons]);supports=[]
for y in [-325,-225,-125,-25,40]:
 xmin=max(-505,y-435) if y>-70 else -505
 beam('structure.crossbeam.'+str(y),(xmin,y,-40),(-115,y,-40),3,G,'structure_base')
 for x in [-490,-390,-290,-190,-120]:
  if x<xmin:continue
  hit=hulltree.ray_cast(Vector((x,y,-36)),Vector((0,0,-1)),300)
  if hit[0] and hit[0].z<-46:
   zz=hit[0].z;id='structure.hull_support.%d.%d'%(x,y);beam(id,(x,y,zz+1),(x,y,-42),2.5,G,'structure_base');box(id+'.foot',(x,y,zz+1),(9,9,2),D,'structure_base');supports.append({'id':id,'base':[x,y,zz+1],'hull_z':zz,'top_z':-42})
for x in [-480,-380,-280,-180]:beam('structure.longeron.'+str(x),(x,-332,-39),(x,min(48,x+435),-39),2,G,'structure_base')
# Main pressure frames, regular stations with diagonal knees; all below outer hull.
for y in [-325,-240,-155,-70,20]:
 xmin=max(-511,y-439) if y>-70 else -511
 for x in [xmin,-109]:beam('structure.rib.post.%d.%d'%(x,y),(x,y,-42),(x,y,14),2,G,'pressure_walls')
 beam('structure.rib.crown.'+str(y),(xmin,y,14),(-109,y,14),2,G,'structure_roof')
# Rebuild nine functional rooms on three decks. The fourth room becomes a true stacked atrium.
source=json.loads((RUN/'data/source_map_plan.json').read_text());rooms=source['rooms'];levels={'r01':-18,'r02':-18,'r03':-18,'r04':-18,'r05':-2,'r06':-2,'r07':-34,'r08':-34,'r09':-2}
for rec in rooms:
 id=rec['id'];rec['floor_z']=z=levels[id];cx,cy=rec['center'];w,l=rec['size'];h=rec['height'];module='map_'+id
 if id=='r04':continue
 box(id+'.floor',(cx,cy,z-1),(w,l,2),F,module)
 box(id+'.roof',(cx,cy,z+h+.5),(w+2,l+2,1),D,'map_roofs')
 for side,c,low,high in [('E',cx+w/2+.5,cy-l/2,cy+l/2),('W',cx-w/2-.5,cy-l/2,cy+l/2),('N',cy+l/2+.5,cx-w/2,cx+w/2),('S',cy-l/2-.5,cx-w/2,cx+w/2)]:
  wall(id+'.wall.'+side,'X' if side in ['E','W'] else 'Y',c,low,high,z,h,rec['doors'].get(side,[]),module)
  for k,g in enumerate(rec['doors'].get(side,[])):portal(id+'.portal.'+side+str(k),(c,g) if side in ['E','W'] else (g,c),z,'X' if side in ['E','W'] else 'Y',module=module)
 # Faceted overhead ribs and wall machinery panels away from center door routes.
 for j,t in enumerate([-.32,.32]):
  yy=cy+l*t
  for s in [-1,1]:
   beam(id+'.rib.leg.%d.%d'%(j,s),(cx+s*(w/2-1.4),yy,z),(cx+s*(w/2-1.4),yy,z+h-2),.7,G,module)
   beam(id+'.rib.knee.%d.%d'%(j,s),(cx+s*(w/2-1.4),yy,z+h-2),(cx+s*(w/2-4),yy,z+h-.6),.7,G,module)
  beam(id+'.rib.top.%d'%j,(cx-w/2+4,yy,z+h-.6),(cx+w/2-4,yy,z+h-.6),.7,G,module)
 for j,(sx,sy) in enumerate([(-1,-1),(-1,1),(1,-1),(1,1)]):
  x=cx+sx*w*.27;y=cy+sy*l*.27
  if id=='r02':
   box(id+'.cargo_base.'+str(j),(x,y,z+.4),(17,20,.8),D,module)
   box(id+'.cargo.'+str(j),(x,y,z+3),(13,17,5),G,module,bevel=.7)
   for off in [-4,4]:box(id+'.strap.%d.%d'%(j,off),(x+off,y,z+5.6),(.6,17,.4),P,module)
  elif id=='r03':
   cyl(id+'.fabricator.'+str(j),(x,y,z+1),9,2,D,module);ring(id+'.fabricator_ring.'+str(j),(x,y,z+2.1),9,8,.2,C,module)
   for k in range(3):
    a=k*math.tau/3;xx=x+8*math.cos(a);yy=y+8*math.sin(a);beam(id+'.machine_leg.%d.%d'%(j,k),(xx,yy,z),(xx,yy,z+8),.8,G,module);beam(id+'.tool_arm.%d.%d'%(j,k),(xx,yy,z+8),(x+3*math.cos(a),y+3*math.sin(a),z+5),.6,P,module)
  elif id=='r07':
   cyl(id+'.capacitor.'+str(j),(x,y,z+4),6,8,P,module)
   for k in range(5):ring(id+'.coil.%d.%d'%(j,k),(x,y,z+1.5+k*1.3),6.5,5.9,.3,G if k%2 else R,module)
   box(id+'.power_base.'+str(j),(x,y,z+.3),(15,15,.6),D,module)
  elif id=='r08':
   box(id+'.exchanger.'+str(j),(x,y,z+3),(12,14,6),D,module,bevel=.5)
   for k in range(8):box(id+'.fin.%d.%d'%(j,k),(x-5+k*1.4,y,z+3),(0.35,14.5,6.3),G,module)
   pipe(id+'.coolant_feed.'+str(j),[(x,y,z+6),(x,y,z+9),(cx+sx*35,y,z+9)],.5,T,module)
  elif rec['kind']=='intel':
   box(id+'.data_pedestal.'+str(j),(x,y,z+.3),(8,8,.6),D,module)
   for k in [-1,0,1]:
    o=cyl(id+'.memory_spire.%d.%d'%(j,k),(x+k*2,y,z+2.5),.8,4.4,T if id=='r05' else P2,module,n=6);o.rotation_euler.z=math.pi/6
   box(id+'.console.'+str(j),(x,y-3,z+1.3),(6,1.6,2.6),G,module,bevel=.3);o=box(id+'.display.'+str(j),(x,y-3.6,z+2.2),(5,.15,1),C,module);o.rotation_euler.x=math.radians(20)
  elif id=='r06':
   box(id+'.control.'+str(j),(x,y,z+1),(8,3,2),G,module,bevel=.4);box(id+'.control_glass.'+str(j),(x,y,z+2.1),(7,2.4,.2),C,module)
  else:
   box(id+'.decon_pod.'+str(j),(x,y,z+2.5),(4,5,5),P,module,bevel=.6);box(id+'.decon_strip.'+str(j),(x,y-2.6,z+2.8),(.3,.12,3.6),C,module)
 for s in [-1,1]:box(id+'.floor_waylight.'+str(s),(cx+s*(w/2-2),cy,z+.025),(.3,l-4,.05),T if rec['kind']=='intel' else A,module)
 # Human-scale tile seams; shared simple bar geometry is linked below.
 for yy in range(int(cy-l/2+8),int(cy+l/2),12):box(id+'.floor_seam.'+str(yy),(cx,yy,z+.012),(w-3,.045,.02),D,module)
 label('label.'+id,rec['name']+' / '+('L-1' if z==-34 else 'L0' if z==-18 else 'L1'),(cx,cy+5,z+.09),min(3,w/22),W)
# The hangar is separated by two independently actuated pressure doors in r01.
for x in [-5,45]:
 for s in [-1,1]:
  root=empty('airlock.%d.slide.%d'%(x,s),(x,-280+s*9,-15),'airlock');root['axis']='Y';root['travel_m']=6
  box('airlock.%d.leaf.%d'%(x,s),(0,0,0),(1.2,5.8,5.8),P,'airlock',root,.25)
# Corridor volumes follow the actual elevation of their deck; a dedicated backup stair replaces one edge.
links=[]
def corridor(id,points,z,width=12,module='map_links'):
 for j,(a,b) in enumerate(zip(points,points[1:])):
  ax,ay=a;bx,by=b;hor=ay==by;length=abs(bx-ax)+abs(by-ay);mx=(ax+bx)/2;my=(ay+by)/2
  box(id+'.%d.floor'%j,(mx,my,z-.5),(length if hor else width,width if hor else length,1),F,module)
  box(id+'.%d.roof'%j,(mx,my,z+7),(length if hor else width+2,width+2 if hor else length,1),D,'map_roofs')
  for s in [-1,1]:box(id+'.%d.wall.%d'%(j,s),(mx,my+s*(width/2+.5),z+3.25) if hor else (mx+s*(width/2+.5),my,z+3.25),(length,1,6.5) if hor else (1,length,6.5),W,module)
  box(id+'.%d.guide'%j,(mx,my,z+.025),(length,.15,.05) if hor else (.15,length,.05),A,module)
 links.append({'id':id,'points':[[x,y,z] for x,y in points]})
for id,points,z in [('dock_airlock',[(70,-280),(45,-280)],-18),('airlock_cargo',[(-5,-280),(-50,-280)],-18),('cargo_fab',[(-170,-280),(-240,-280)],-18),('fab_hub',[(-290,-230),(-290,-170)],-18),('lower_coolant_hub',[(-405,-140),(-325,-140)],-34),('lower_gen_coolant',[(-450,-235),(-450,-180)],-34),('upper_hub_archive',[(-255,-140),(-185,-140)],-2),('upper_archive_control',[(-150,-110),(-150,-85)],-2),('upper_hub_vault',[(-290,-110),(-290,-10)],-2),('upper_control_core',[(-115,-55),(-88,-55)],-2)]:corridor(id,points,z)
# Turned upper backup connection, walls trimmed around 12m turning square.
corridor('upper_vault_control_a',[(-255,15),(-156,15)],-2)
corridor('upper_vault_control_b',[(-150,9),(-150,-25)],-2)
box('upper_vault_control.turn',(-150,15,-2.5),(12,12,1),F,'map_links');links.append({'id':'upper_vault_control_turn','points':[[-156,15,-2],[-150,15,-2],[-150,9,-2]]})
# Vertical transport: explicit stair mesh, tread edges and handrails.
stairs=[]
def stair(id,a,b,width=6,module='stairs'):
 a,b=Vector(a),Vector(b);dz=b.z-a.z;horizontal=Vector((b.x-a.x,b.y-a.y,0));L=horizontal.length;u=horizontal.normalized();v=Vector((-u.y,u.x,0));steps=round(abs(dz)/.2);tread=L/steps;rise=dz/steps
 # One watertight extrusion with a saw-tooth walking profile, no collection of floating steps.
 profile=[(0,-1)]
 for i in range(steps):profile.extend([(i*tread,(i+1)*rise),((i+1)*tread,(i+1)*rise)])
 profile.append((L,dz-1));n=len(profile);verts=[tuple(a+u*t+Vector((0,0,z))+v*s*width/2) for s in [-1,1] for t,z in profile];faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 normals(mesh(id+'.treads',verts,faces,F,module))
 # Clear walking corridor 6m. Rails outside its bounds, with linked repeating tread nosings.
 for i in range(steps):
  p=a+u*((i+.98)*tread)+Vector((0,0,(i+1)*rise+.012));beam(id+'.nosing.%d'%i,p-v*(width/2-.08),p+v*(width/2-.08),.035,A,module)
 for s in [-1,1]:
  aa=a+v*s*(width/2+.1);bb=b+v*s*(width/2+.1);beam(id+'.handrail.'+str(s),aa+Vector((0,0,1.1)),bb+Vector((0,0,1.1)),.12,G,module)
  for k in range(9):
   p=aa+(bb-aa)*k/8;beam(id+'.post.%d.%d'%(s,k),p,p+Vector((0,0,1.1)),.1,G,module)
 stairs.append({'id':id,'a':list(a),'b':list(b),'width':width,'steps':steps,'rise':abs(rise),'tread':tread})
# Atrium: main/upper perimeter galleries surround real openings.
for deck,z in [('lower',-34),('main',-18),('upper',-2)]:
 mod='hub_'+deck
 if deck=='lower':box('hub.lower.floor',(-290,-140,z-1),(70,60,2),F,mod)
 else:
  for side,cx,cy,w,l in [('S',-290,-166,70,8),('N',-290,-114,70,8),('W',-321,-140,8,44),('E',-259,-140,8,44)]:box('hub.'+deck+'.floor.'+side,(cx,cy,z-1),(w,l,2),F,mod)
  # Openings in south rail for the arriving/departing stairs.
  for k,(a,b) in enumerate([((-325,-162),(-305,-162)),((-297,-162),(-293,-162)),((-285,-162),(-255,-162)),((-317,-162),(-317,-118)),((-263,-162),(-263,-118)),((-317,-118),(-263,-118))]):rail('hub.'+deck+'.rail.%d'%k,a,b,z,mod)
 doors={'E':[-122]+([-140] if deck=='upper' else []),'W':[-140] if deck=='lower' else [],'S':[-290] if deck=='main' else [],'N':[-290] if deck=='upper' else []}
 h=16 if deck!='upper' else 12
 for side,c,lo,hi in [('E',-254.5,-170,-110),('W',-325.5,-170,-110),('S',-170.5,-325,-255),('N',-109.5,-325,-255)]:wall('hub.'+deck+'.wall.'+side,'X' if side in ['E','W'] else 'Y',c,lo,hi,z,h,doors[side],mod,ma=P)
 for x in [-322,-258]:beam('hub.'+deck+'.column.'+str(x),(x,-168,z),(x,-168,z+h),.7,G,mod)
 for x in [-301,-289]:box('hub.'+deck+'.stair_approach.'+str(x),(x,-160.5,z-.5),(6,5,1),F,mod)
 label('label.hub.'+deck,deck.upper()+' DECK',(-290,-167,z+.1),2,W)
 # Three separate shaft landing branches.
 corridor('lift_access_'+deck,[(-255,-122),(-244,-122)],z,width=6,module=mod)
for deck,z in [('lower',-34),('main',-18)]:
 stair('hub.stair.'+deck+'.A',(-301,-158,z),(-301,-142,z+8))
 box('hub.stair.'+deck+'.turn',(-295,-139,z+7.5),(18,6,1),F,'stairs')
 stair('hub.stair.'+deck+'.B',(-289,-142,z+8),(-289,-158,z+16))
 rail('hub.stair.'+deck+'.turnrail',(-304,-136),(-286,-136),z+8,'stairs')
box('hub.roof',(-290,-140,10.5),(72,62,1),D,'map_roofs')
# Backup stairs descend from fabrication to lower engineering.
corridor('backup_stair_approach',[(-340,-280),(-356,-280)],-18)
stair('backup.engineering',(-356,-280,-18),(-388,-280,-34),8)
corridor('backup_stair_exit',[(-388,-280),(-405,-280)],-34)
# Dedicated stairwell walls below the deck opening; keep broad headroom above steps.
for y in [-286.5,-273.5]:box('backup.stairwell.wall.'+str(y),(-372,-280+(y+280),-22),(34,1,24),W,'stairs')
# Three-stop lift shaft, separate platform and guides. Stair routes do not depend on it.
for x in [-242,-234]:
 for y in [-129,-115]:beam('lift.guide.%d.%d'%(x,y),(x,y,-38),(x,y,13),.45,G,'lift')
for z in [-34,-18,-2]:
 for y in [-129,-115]:box('lift.landing_frame.%d.%d'%(z,y),(-238,y,z+2.5),(12,1,5),P,'lift')
 box('lift.rear.'+str(z),(-232,-122,z+7),(1,16,16),D,'lift')
 box('lift.entry_header.'+str(z),(-244,-122,z+10),(1,16,12),P,'lift')
 for sy in [-1,1]:box('lift.entry_post.%d.%d'%(z,sy),(-244,-122+sy*6,z+2),(1,4,4),P,'lift')
 if z!=-18:
  for sy in [-1,1]:
   rt=empty('lift.gate.%d.%d'%(z,sy),(-244,-122+sy*2,z+2),'lift');rt['axis']='Y';rt['travel_m']=4;box(rt.name+'.leaf',(0,0,0),(1,4,4),D,'lift',rt)
pivot=empty('lift.platform.pivot',(-238,-122,-18),'lift');pivot['axis']='Z';pivot['stops_m']='-34,-18,-2';pivot['animation_status']='geometry only, parked at L0'
box('lift.platform',(0,0,-.4),(11,14,.8),G,'lift',pivot);box('lift.pit',(-238,-122,-38.5),(14,18,1),D,'lift');box('lift.overhead',(-238,-122,14),(14,18,2),P,'lift')
# Upper core gallery and stair to the protected lower core deck.
gallery=ring('core_access.upper_gallery',(0,-67.5,-2.5),93,74,1,G,'core_access',n=96)
cut_surface(gallery,(-81,15.5,-3),(-71,51.5,3))
# Solid top landing aligns with the former west-wall aperture.
box('core_access.top_landing',(-83,-56,-2.5),(20,8,1),G,'core_access')
stair('core_access.descent',(-76,-52,-2),(-76,-20,-18),6,'core_access')
# Cover uncovered end before ground deck, avoiding a step larger than 0.2m.
for i in range(48):
 a=i*math.tau/48;b=(i+1)*math.tau/48
 if math.cos((a+b)/2)<-.75 and math.sin((a+b)/2)>0:continue
 beam('core_access.gallery_rail.%d'%i,(74*math.cos(a),-67.5+74*math.sin(a),-.9),(74*math.cos(b),-67.5+74*math.sin(b),-.9),.16,W,'core_access')
# Continuous below-deck ship systems: two cooling lines and main power trunk.
for s in [-1,1]:
 pipe('systems.coolant.'+str(s),[(-426,-118+s*3,-28),(-426,-118+s*3,-40),(-360,-118+s*3,-40),(-360,-75+s*3,-40),(-88,-75+s*3,-40),(-50,-75+s*3,-40),(-50,-75+s*3,-20)],.65,T if s==1 else C)
pipe('systems.power_spine',[(0,-67.5,-42),(0,-650,-42),(0,-650,0)],1.5,G)
pipe('systems.power_branch',[(-474,-304,-30),(-474,-304,-40),(-180,-304,-40),(-180,-67.5,-40),(0,-67.5,-40)],1.1,A)
for y in [-600,-480,-360,-240,-120]:ring('systems.power_coupling.'+str(y),(0,y,-42),2,1.4,1,G,'systems',n=16).rotation_euler.x=math.pi/2
# Shared-mesh repeated panel/bulkhead details (safe for independent module transforms).
linked={}
for o in bpy.data.objects:
 if o.type=='MESH' and o.name not in protected and '.nosing.' in o.name:
  # All nosings are world-space meshes; preserve them individually for correct transforms.
  pass
# Additional human references and interior lighting: layout does not change aircraft scale.
for rec in rooms:
 x,y=rec['center'];z=rec['floor_z'];x+=8;y+=6
 if rec['id']=='r04':x,y=-319,-164
 cyl('person.'+rec['id'],(x,y,z+.7),.23,1.4,A,'reference',n=10);cyl('person.'+rec['id']+'.head',(x,y,z+1.6),.18,.4,W,'reference',n=10)
for id,pos,power,size in [('atrium',(-290,-135,7),18000,26),('coolant',(-450,-140,-23),14000,40),('cargo',(-110,-280,-7),18000,40),('core',(-40,-55,65),180000,90),('archive',(-150,-140,4.5),7000,30)]:
 d=bpy.data.lights.new('V03 light '+id,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new('V03 light '+id,d);coll('presentation').objects.link(o);o.location=pos
sc=bpy.context.scene;sc.cycles.samples=16;sc.render.resolution_x=1600;sc.render.resolution_y=1100
for id,loc,target,ortho,lens in [('exterior',(2200,-3300,2100),(0,-30,15),3150,45),('architecture',(-950,-1000,650),(-210,-170,-15),940,45),('section',(-850,-650,230),(-290,-135,-15),630,45),('atrium',(-345,-220,75),(-285,-138,-10),160,45),('stairs_eye',(-312,-165,-15.9),(-290,-137,-5),None,24),('engineering',(-450,-171,-31.9),(-419,-121,-30),None,25),('core_access',(-130,-140,78),(-45,-46,-7),250,45),('lower',(-295,-140,900),(-295,-140,-34),650,45),('main',(-220,-170,900),(-220,-170,-18),760,45),('upper',(-230,-65,900),(-230,-65,-2),610,45)]:camera('V03_'+id,loc,target,ortho,lens)
sc.camera=bpy.data.objects['V03_architecture']
# Explicit inspection routes, based on geometry interfaces rather than room-center graph alone.
routes=[]
def route(id,pts):routes.append({'id':id,'points':pts})
for e in links:
 pts=e['points']
 if e['id'].startswith('lift_access_'):pts=[pts[0],[-246,-122,pts[0][2]]]
 route(e['id'],pts)
for rec in rooms:
 if rec['id']=='r04':continue
 cx,cy=rec['center'];w,l=rec['size'];z=rec['floor_z']
 for side,vals in rec['doors'].items():
  for g in vals:
   pt={'E':[cx+w/2+1,g,z],'W':[cx-w/2-1,g,z],'N':[g,cy+l/2+1,z],'S':[g,cy-l/2-1,z]}[side];route(rec['id']+'.'+side,[[cx,cy,z],pt])
route('hub.main_stair_entry',[[-290,-171,-18],[-290,-166,-18],[-301,-166,-18],[-301,-158,-18]])
route('hub.lower_to_stairs',[[-326,-140,-34],[-321,-140,-34],[-321,-166,-34],[-301,-166,-34],[-301,-158,-34]])
for st in stairs:route(st['id'],[st['a'],st['b']])
for label,z in [('lower',-34),('main',-18)]:
 route('hub.turn.'+label,[[-301,-142,z+8],[-301,-139,z+8],[-289,-139,z+8],[-289,-142,z+8]])
 route('hub.top_exit.'+label,[[-289,-158,z+16],[-289,-166,z+16],[-259,-166,z+16],[-259,-140,z+16]])
route('hub.upper_archive',[[-259,-140,-2],[-254,-140,-2]])
route('hub.upper_vault',[[-259,-140,-2],[-259,-114,-2],[-290,-114,-2],[-290,-109,-2]])
route('core.gallery_landing',[[-88,-55,-2],[-76,-55,-2],[-76,-52,-2]])
route('core.lower_destination',[[-76,-20,-18],[-76,-17,-18],[-64,-17,-18]])
# Level metadata also drives view filtering, not geometry tests.
for o in bpy.data.objects:
 if o.get('module','')[4:] in levels and o.get('module','').startswith('map_'):
  rid=o['module'][4:];o['deck_z']=levels[rid]
for o in bpy.data.objects:
 if o.name in protected or o.type!='MESH':continue
 # Share exact identical mesh payloads while retaining stable object IDs/transforms.
 key=(len(o.data.vertices),tuple(tuple(round(c,5) for c in v.co) for v in o.data.vertices),tuple(tuple(p.vertices) for p in o.data.polygons),tuple(m.name for m in o.data.materials))
 if key in linked:o.data=linked[key]
 else:linked[key]=o.data
bpy.context.view_layer.update()
manifest={'units':'metres','front':'-Y','objects':[{'id':o.get('asset_id',o.name),'module':o.get('module','presentation'),'parent':o.parent.name if o.parent else None,'position':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'type':o.type,'deck_z':o.get('deck_z'),'motion':{k:o[k] for k in ['axis','travel_m','stops_m','animation_status'] if k in o}} for o in bpy.data.objects]};(RUN/'data/scene_manifest.json').write_text(json.dumps(manifest,indent=2))
(RUN/'data/architecture.json').write_text(json.dumps({'levels':{'lower':-34,'main':-18,'upper':-2},'rooms':rooms,'stairs':stairs,'routes':routes,'supports':supports,'footprint':footprint,'original_flight_route':source['flight_route'],'assumptions':['artificial gravity','pressurized compartments','fictional alien industrial construction'],'lift':'parked at L0; nonfunctional geometry; stairs connect all required decks'},indent=2))
save_start=time.monotonic();save(RUN/'workfiles/mantis_v03_candidate.blend');(RUN/'data/build_stats.json').write_text(json.dumps({'objects':len(bpy.data.objects),'unique_meshes':len(set(o.data for o in bpy.data.objects if o.type=='MESH')),'build_seconds':save_start-start,'save_seconds':time.monotonic()-save_start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'blender':bpy.app.version_string},indent=2));print('V03_BUILT',len(bpy.data.objects),len(stairs),len(routes))
