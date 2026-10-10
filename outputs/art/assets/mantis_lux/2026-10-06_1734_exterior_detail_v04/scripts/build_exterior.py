import sys,time,resource,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from shell_geometry import surface_xy,N,skin,split_polygon
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
start=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_v03.blend'))
for o in list(bpy.data.objects):
 if o.name.startswith('armor.'):bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
# Add local repair shells over legacy clipping defects without changing the source hull.
repair_trees=[]
for lower in [False,True]:
 rings=[(.002,-74),(.24,-74),(.50,-63),(.76,-34),(1,8)] if lower else [(.002,142),(.24,142),(.50,122),(.76,70),(1,8)]
 tmp=skin('temporary_uncut',rings,'construction',None,6 if lower else 7)
 vv=[];ff=[]
 for poly in list(tmp.data.polygons)[:8*N]:
  if poly.index%2!=(1 if lower else 0):continue
  pts=[tmp.data.vertices[i].co*1.5 for i in poly.vertices]
  for axis,bound,less in [(0,35,False),(0,325,True),(1,-445,False),(1,-325,True)]:pts,_=split_polygon(pts,axis,bound,less)
  if len(pts)<3:continue
  j=len(vv);vv.extend(tuple(p+Vector((0,0,-1 if lower else 1))) for p in pts);ff.append(tuple(range(j,j+len(pts))))
 bpy.data.objects.remove(tmp,do_unlink=True)
 ob=mesh('ext.repair_skin.'+('lower' if lower else 'upper'),vv,ff,bpy.data.materials['03 | Deep hull' if lower else '01 | Mantis violet'],'ext_repair')
 # No solidify displacement into protected interior; external surface only.
 repair_trees.append(ob)
bpy.context.view_layer.update()
def shell_tree(name,repair):
 vs=[];fs=[]
 for ob in [bpy.data.objects[name],repair]:
  k=len(vs);vs.extend(ob.matrix_world@v.co for v in ob.data.vertices);fs.extend([k+i for i in p.vertices] for p in ob.data.polygons)
 return BVHTree.FromPolygons(vs,fs)
U=shell_tree('hull.upper',repair_trees[0]);L=shell_tree('hull.lower',repair_trees[1])
def height(x,y,lower=False):
 hit=(L if lower else U).ray_cast(Vector((x,y,-1000 if lower else 1000)),Vector((0,0,1 if lower else -1)))
 return hit[0].z if hit[0] is not None else None
P=mat('ext | Ceramic violet',(.125,.077,.205),.65);P2=mat('ext | Violet edge',(.22,.145,.32),.65);D=mat('ext | Graphite',(.027,.036,.052),.8);G=mat('ext | Brushed bronze',(.32,.21,.095),.78);S=mat('ext | Titanium',(.29,.32,.36),.78);R=mat('ext | Ember',(.65,.012,.025),.4,2);C=mat('ext | Cyan signal',(.015,.25,.33),.3,1.8)
attachments=[];panels=[]
def parent_world(o,p):
 bpy.context.view_layer.update();w=o.matrix_world.copy();o.parent=p;o.matrix_parent_inverse=p.matrix_world.inverted();o.matrix_world=w;return o

def point(r,k):
 i=int(math.floor(k))%N;t=k-math.floor(k);a=Vector(surface_xy(r,i));b=Vector(surface_xy(r,(i+1)%N));q=(a*(1-t)+b*t)*1.5;return q
# Plates follow actual hull strips. A centre angular vertex follows each original facet break.
for band,(ra,rb) in enumerate([(.265,.37),(.38,.485),(.525,.63),(.64,.745),(.785,.868),(.88,.968)]):
 for i in range(N):
  xy=[point(r,k) for r in [ra,rb] for k in [i+.10,i+.50,i+.90]]
  zs=[height(*q) for q in xy]
  if None in zs:continue
  center=sum((Vector((q.x,q.y,z)) for q,z in zip(xy,zs)),Vector())/6
  if math.hypot(center.x,center.y+67.5)<202:continue
  # Preserve forward mouth/nozzle and existing dorsal-spine footprints.
  if abs(center.x)<58:continue
  if any(150<q.x<215 and q.y<-605 for q in xy):continue
  # New method: a whole narrow planar panel must fit; no sampled jagged mesh.
  fit=True
  for quad in [(0,1,4,3),(1,2,5,4)]:
   ps=[Vector((xy[k].x,xy[k].y,zs[k])) for k in quad]
   for aa in range(9):
    for bb in range(9):
     u,v=aa/8,bb/8;p=ps[0]*(1-u)*(1-v)+ps[1]*u*(1-v)+ps[2]*u*v+ps[3]*(1-u)*v;z=height(p.x,p.y)
     if z is None or p.z+1.4-z<.35 or p.z+1.4-z>5:fit=False
  if not fit:continue
  verts=[(q.x,q.y,z+d) for d in [1.4,6.4] for q,z in zip(xy,zs)]
  faces=[]
  for k in [0,1]:faces.extend([(k,k+1,k+4,k+3),(k+6,k+9,k+10,k+7)])
  edge=[0,1,2,5,4,3]
  for a,b in zip(edge,edge[1:]+edge[:1]):faces.append((a,a+6,b+6,b))
  ident='ext.plate.%d.%02d'%(band,i);o=mesh(ident,verts,faces,P2 if (i//2+band)%5==0 else P,'ext_armor')
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
  mod=o.modifiers.new('Machined edges','BEVEL');mod.width=.55;mod.segments=2
  for q,z in zip(xy,zs):attachments.append({'id':ident,'side':'upper','xy':list(q),'base_z':z+1.4,'offset':1.4})
  panels.append(ident)
  # Short inset edge ribs articulate selected panels without filling every surface.
  if band in [1,3] and i%4==0:
   a=Vector(verts[7]);b=Vector(verts[10]);v=b-a
   beam(ident+'.seam',a+v*.15+Vector((0,0,1.3)),a+v*.82+Vector((0,0,1.3)),1.5,G,'ext_armor_trim')
# Surface service cassettes: independent cover pivots with fitted feet.
def cassette(id,x,y,w,l,lower=False):
 corners=[(x+sx*w/2,y+sy*l/2) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 z=[height(*q,lower) for q in corners]
 if None in z:return
 sign=-1 if lower else 1
 dx=Vector((w,0,((z[1]+z[2])-(z[0]+z[3]))/2)).normalized();dy=Vector((0,l,((z[2]+z[3])-(z[0]+z[1]))/2)).normalized();normal=dx.cross(dy).normalized();dy=normal.cross(dx).normalized()
 rotation=Matrix((dx,dy,normal)).transposed()
 center=Vector((x,y,sum(z)/4))+normal*(sign*7)
 root=empty(id+'.mount',center,'ext_ventral' if lower else 'ext_services');root.rotation_euler=rotation.to_euler();module=root['module'];bpy.context.view_layer.update()
 low=[];high=[]
 for idx,((px,py),zz) in enumerate(zip(corners,z)):
  local=root.matrix_world.inverted()@Vector((px,py,zz));low.append(Vector((px,py,zz)));high.append(root.matrix_world@Vector((local.x,local.y,0)))
  foot=beam(id+'.foot.'+str(idx),low[-1],high[-1],3,G,module);parent_world(foot,root)
  attachments.append({'id':foot.name,'side':'lower' if lower else 'upper','xy':[px,py],'base_z':zz,'offset':0})
 # Closed tapered plinth replaces an implausibly suspended horizontal table.
 ob=mesh(id+'.skirt',[tuple(p) for p in low+high],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],D,module);parent_world(ob,root)
 box(id+'.bed',(0,0,0),(w+6,l+6,4),D,module,root,1)
 # Slats have small actuator roots for future louver motion.
 for k in range(9):
  yy=-l*.43+k*l*.1075;p=empty(id+'.louver.pivot.'+str(k),(0,yy,sign*3),module,root);p['axis']='X';p['range_deg']='0,35'
  slab=box(id+'.louver.'+str(k),(0,0,sign*2),(w,l*.072,3),S if lower else P2,module,p,.8);slab.rotation_euler.x=sign*.12
 for sx in [-1,1]:box(id+'.rail.'+str(sx),(sx*(w/2+2),0,sign*4),(2.5,l+4,4),G,module,root,.6)
 box(id+'.status',(0,l*.49,sign*3.2),(w*.6,1.2,1),C,module,root)
 return root
for s in [-1,1]:
 for j,(x,y,w,l) in enumerate([(300,-330,48,65),(410,-275,42,65),(130,205,28,65),(480,-440,55,52)]):cassette('ext.radiator.%d.%d'%(s,j),s*x,y,w,l)
 for j,(x,y,w,l) in enumerate([(210,-330,58,85),(390,-245,65,90),(110,230,34,66)]):cassette('ext.belly_service.%d.%d'%(s,j),s*x,y,w,l,True)
# Spine ribbing is parented to the retained source plates, using their local coordinates.
for i in range(6):
 base=bpy.data.objects['spine.%02d'%i];dims=Vector(base.dimensions);sx,sy,sz=[dims[k]/base.scale[k] for k in range(3)]
 for side in [-1,1]:
  for k in [-.31,0,.31]:box('ext.spine.%d.%d.%s'%(i,side,str(k)),(side*sx*.43,k*sy,9),(sx*.13,5,4),D,'ext_spine',base,.8)
 for k in [-.36,.36]:box('ext.spine.%d.cross.%s'%(i,str(k)),(0,k*sy,12),(sx*.8,2.4,1.4),S,'ext_spine',base,.35)
# Dorsal circular assembly: exterior segmented rim and clamp pistons. Existing red rings preserved.
root=empty('ext.dorsal.mount',(0,-67.5,220.5),'ext_dorsal')
ring('ext.dorsal.skirt',(0,0,-3),192,184,14,D,'ext_dorsal',root,96)
for i in range(24):
 a=i*math.tau/24;r=184
 o=box('ext.dorsal.tooth.%02d'%i,(r*math.cos(a),r*math.sin(a),6),(12,9,12),G,'ext_dorsal',root,1);o.rotation_euler.z=a
 # radial fluid ram atop the retained clamp gaps
 if i%2:
  p=Vector((math.cos(a),math.sin(a),0));a1=Vector((0,-67.5,0))+p*158+Vector((0,0,237));b1=Vector((0,-67.5,0))+p*181+Vector((0,0,235));o=beam('ext.dorsal.ram.%02d'%i,a1,b1,3.5,S,'ext_dorsal');parent_world(o,root)
# Preserve original four turrets, add yaw/pitch-following armor, housings and barrel heat sleeves.
for i in range(4):
 sc=1 if i<2 else .72;yaw=bpy.data.objects['weapon.%d.yaw'%i];rec=bpy.data.objects['weapon.%d.recoil'%i];mount=bpy.data.objects['weapon.%d.mount'%i]
 ring('ext.weapon.%d.bearing'%i,(0,0,5),44*sc,40*sc,4,D,'ext_weapons',mount,48)
 for s in [-1,1]:
  box('ext.weapon.%d.cheek.%d'%(i,s),(s*30*sc,0,9*sc),(6*sc,57*sc,23*sc),G,'ext_weapons',yaw,2*sc)
  for k in range(5):box('ext.weapon.%d.vent.%d.%d'%(i,s,k),(s*34*sc,(-23+k*10)*sc,11*sc),(1.5*sc,4*sc,14*sc),D,'ext_weapons',yaw,.5)
  for k,yy in enumerate([-26,-45,-64]):
   o=ring('ext.weapon.%d.sleeve.%d.%d'%(i,s,k),(s*16*sc,yy*sc,0),7.5*sc,6*sc,5*sc,G,'ext_weapons',rec,24);o.rotation_euler.x=math.pi/2
 box('ext.weapon.%d.sensor'%i,(0,-37*sc,25*sc),(19*sc,8*sc,7*sc),D,'ext_weapons',yaw,1.5)
 box('ext.weapon.%d.sensor_glass'%i,(0,-41.1*sc,25*sc),(13*sc,.6*sc,3*sc),C,'ext_weapons',yaw,.2)
# Laser: cooling rings, armored segmented muzzle and eight focus shoes all follow original mechanics.
rec=bpy.data.objects['laser.recoil'];focus=bpy.data.objects['laser.focus_pivot'];base=bpy.data.objects['laser.mount']
for i,y in enumerate([-70,-80,-115,-125,-158,-169]):
 o=ring('ext.laser.heat_sink.%d'%i,(0,y,0),59,49,3,G,'ext_laser',rec,64);o.rotation_euler.x=math.pi/2
for i in range(12):
 a=i*math.tau/12;x,z=61*math.cos(a),61*math.sin(a)
 o=box('ext.laser.muzzle_segment.%02d'%i,(x,-200,z),(10,26,8),P2,'ext_laser',rec,1.5);o.rotation_euler.y=-a
 o=box('ext.laser.muzzle_fastener.%02d'%i,(x,-215,z),(3,2.5,3),S,'ext_laser',rec,.5)
for i in range(8):
 a=i*math.tau/8;x,z=43*math.cos(a),43*math.sin(a)
 o=box('ext.laser.focus_shoe.%02d'%i,(x,-10,z),(7,7,4),D,'ext_laser',focus,1);o.rotation_euler.y=-a
# Two external cradle struts tie the breech into the side shell without crossing the muzzle/entry.
for s in [-1,1]:
 for j,y in enumerate([-805,-835]):
  x=s*90;z=height(x,y)
  if z is not None:
   foot=box('ext.laser.cradle_foot.%d.%d'%(s,j),(x,y,z+2),(18,25,6),G,'ext_laser',bevel=2)
   o=beam('ext.laser.cradle.%d.%d'%(s,j),(x,y,z+4),(s*67,y,65),9,D,'ext_laser')
   attachments.append({'id':foot.name,'side':'upper','xy':[x,y],'base_z':z,'offset':0})
# Compact entry portal: 40x24 opening retained; all new ornament stays outside x160..200/z-18..6.
for s in [-1,1]:
 box('ext.entry.jamb.'+str(s),(180+s*25,-813,-6),(5,7,26),D,'ext_entry',bevel=1)
 for z in [-14,-6,2]:box('ext.entry.clamp.%d.%d'%(s,z),(180+s*26,-817,z),(5,3,3),G,'ext_entry',bevel=.5)
 box('ext.entry.signal.'+str(s),(180+s*22.5,-817,-6),(1.1,.8,13),C,'ext_entry')
box('ext.entry.lintel',(180,-814,10),(35,7,4),G,'ext_entry',bevel=.7)
# inset deck landing stripes remain below flight path
for s in [-1,1]:
 for k in range(5):box('ext.entry.deck_light.%d.%d'%(s,k),(180+s*17.5,-885+k*14,-17.8),(.7,4,.15),C,'ext_entry')
# Ventral reaction-control clusters, mounted to shell, compact within existing silhouette.
for s in [-1,1]:
 for j,(x,y) in enumerate([(520,-320),(260,110)]):
  x*=s;z=height(x,y,True)
  if z is None:continue
  p=empty('ext.rcs.%d.%d.mount'%(s,j),(x,y,z),'ext_ventral');ring('ext.rcs.%d.%d.flange'%(s,j),(0,0,-2),22,15,6,G,'ext_ventral',p,32)
  cyl('ext.rcs.%d.%d.body'%(s,j),(0,0,-8),17,12,D,'ext_ventral',p,32)
  ring('ext.rcs.%d.%d.nozzle'%(s,j),(0,0,-17),20,12,10,P2,'ext_ventral',p,32)
  cyl('ext.rcs.%d.%d.throat'%(s,j),(0,0,-13),11,2,D,'ext_ventral',p,32)
  attachments.append({'id':p.name,'side':'lower','xy':[x,y],'base_z':z,'offset':0})
# Reuse identical evaluated-independent box mesh datablocks.
cache={}
for o in bpy.data.objects:
 if o.name.startswith('ext.') and o.type=='MESH':
  key=(tuple(tuple(v.co) for v in o.data.vertices),tuple(tuple(p.vertices) for p in o.data.polygons),tuple(m.name for m in o.data.materials))
  if key in cache:o.data=cache[key]
  else:cache[key]=o.data
# Default external editing view. Modeling workspace reserved for interior close inspection.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active;v.clip_start=.05 if screen.name=='Modeling' else 2;v.clip_end=1500 if screen.name=='Modeling' else 15000;v.overlay.show_extras=False;v.overlay.show_relationship_lines=False
   if screen.name=='Modeling':v.region_3d.view_location=(-290,-140,-10);v.region_3d.view_distance=95
   else:v.region_3d.view_location=(0,-40,60);v.region_3d.view_distance=2900
cams=[('hero',(2300,-2850,2200),(0,-50,30),3200),('top',(0,-70,3400),(0,-70,0),2950),('rear',(-1800,2400,1200),(0,0,35),3350),('belly',(1800,-2200,-1700),(0,-40,-40),2900),('laser',(310,-1170,180),(10,-755,35),560),('portal',(242,-963,25),(180,-798,-4),150),('dorsal',(460,-640,660),(0,-67,195),780),('turret',(-860,-630,370),(-633,-285,195),390)]
for id,loc,target,ortho in cams:
 cam=camera('V04_'+id,loc,target,ortho);cam.data.clip_start=2
bpy.context.scene.camera=bpy.data.objects['V04_hero']
bpy.context.view_layer.update();manifest=[];tri=0
for o in bpy.data.objects:
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles);e.to_mesh_clear()
 manifest.append({'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module'),'type':o.type,'parent':o.parent.name if o.parent else None})
(RUN/'data/scene_manifest.json').write_text(json.dumps({'objects':manifest},indent=2))
(RUN/'data/attachments.json').write_text(json.dumps({'panels':panels,'attachments':attachments},indent=2))
(RUN/'data/build_stats.json').write_text(json.dumps({'objects':len(bpy.data.objects),'triangles':tri,'meshes':len(set(o.data for o in bpy.data.objects if o.type=='MESH')),'build_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
save(RUN/'workfiles/exterior_candidate.blend')
st=json.loads((RUN/'data/state.json').read_text());st.update(status='candidate_built',attempt_count=st['attempt_count']+1,candidate='workfiles/exterior_candidate.blend',next_action='independent scene validation and visual review');(RUN/'data/state.json').write_text(json.dumps(st,indent=2));print('BUILD_COMPLETE',len(panels),len(bpy.data.objects),tri)
