import sys,time,resource,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils import Matrix
t=time.monotonic();meta=json.loads((RUN/'data/input.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/meta['path']))
P=bpy.data.materials['ext | Ceramic violet'];G=bpy.data.materials['ext | Brushed bronze'];D=bpy.data.materials['ext | Graphite'];S=bpy.data.materials['ext | Titanium']
connections=[]
def rod(name,a,b,r,material,module,parent):
 a,b=Vector(a),Vector(b);o=cyl(name,(a+b)/2,r,(b-a).length,material,module,parent,16);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def brace(name,a,b,width,material,module,parent):
 a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),material,module,parent,.4);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def ram(name,a,b,r,module,parent):
 a,b=Vector(a),Vector(b);d=b-a
 rod(name+'.body',a,a+d*.62,r,G,module,parent);rod(name+'.piston',a+d*.57,b,r*.52,S,module,parent)
 for j,p in enumerate([a,b]):box(name+'.clevis.'+str(j),p,(r*2.6,r*2.2,r*2.6),D,module,parent,.35)
 connections.append({'name':name,'parent':parent.name,'a_local':list(a),'b_local':list(b),'kind':'static telescopic actuator proposal'})
# L: static guide mechanism with a visible carrier behind the muzzle.
root=bpy.data.objects['laser.mount'];module='design_laser'
for side in [-1,1]:
 x=side*94
 box('design.laser.guide.'+str(side),(x,-119,4),(8,124,12),D,module,root,1)
 for j,y in enumerate([-65,-162]):
  box('design.laser.bracket.%d.%d'%(side,j),(side*81,y,4),(32,10,18),G,module,root,1)
  box('design.laser.slide.%d.%d'%(side,j),(x,y,5),(13,18,19),P,module,root,1)
 ram('design.laser.buffer.'+str(side),(side*95,-72,19),(side*95,-167,19),4,module,root)
 # Collar seated on barrel between pre-existing cooling rings.
 for y in [-87,-143]:brace('design.laser.tie.%d.%d'%(side,y),(side*51,y,4),(side*94,y,4),5,S,module,root)
# T: trunnions in the actual pitch axis; dimensions are in inherited 1.5x parent units.
for i in [0,1]:
 yaw=bpy.data.objects['weapon.%d.yaw'%i];pitch=bpy.data.objects['weapon.%d.pitch'%i];module='design_turrets'
 for side in [-1,1]:
  box('design.turret.%d.pedestal.%d'%(i,side),(side*35,-20,11),(9,22,19),D,module,yaw,1)
  o=cyl('design.turret.%d.trunnion.%d'%(i,side),(side*39,-20,15),9,5,G,module,yaw,32);o.rotation_euler.y=math.pi/2
  o=cyl('design.turret.%d.axle.%d'%(i,side),(side*42,-20,15),4.5,2,S,module,yaw,24);o.rotation_euler.y=math.pi/2
  ram('design.turret.%d.return.%d'%(i,side),(side*16,-18,10),(side*16,-63,10),2.8,module,pitch)
  for j,y in enumerate([-18,-63]):box('design.turret.%d.bridge.%d.%d'%(i,side,j),(side*16,y,6),(10,6,9),D,module,pitch,.6)
# P: nozzle actuators remain radially compact and outside the heat shell.
for s in [-1,1]:
 root=bpy.data.objects['next.drive.%d.mount'%s];module='design_propulsion'
 # Four opposed actuators drive a compact synchronization collar; upper support region stays clear.
 o=ring('design.drive.%d.sync_collar'%s,(0,232,0),38,34,4,G,module,root,48);o.rotation_euler.x=math.pi/2
 for j in [0,2,4,6,8,10]:
  a=j*math.tau/12;c=math.cos(a);z=math.sin(a)
  if z>.1:continue
  ram('design.drive.%d.ram.%02d'%(s,j),(36*c,195,36*z),(37*c,232,37*z),1.7,module,root)
  for k,(yy,r0,r1) in enumerate([(195,32,36),(232,34,37)]):brace('design.drive.%d.lug.%02d.%d'%(s,j,k),(r0*c,yy,r0*z),(r1*c,yy,r1*z),3,D,module,root)
 for side in [-1,1]:
  for j,y in enumerate([61,127]):
   rod('design.drive.%d.hinge.%d.%d'%(s,side,j),(side*32,y-6,8),(side*32,y+6,8),2,S,module,root)
   box('design.drive.%d.hinge_seat.%d.%d'%(s,side,j),(side*30.5,y,8),(5,15,5),D,module,root,.5)
# S: same local linkage language at eight dorsal and six ventral cassettes.
for prefix,lower in [('ext.radiator.',False),('ext.belly_service.',True)]:
 for root in [o for o in list(bpy.data.objects) if o.name.startswith(prefix) and o.name.endswith('.mount')]:
  pre=root.name[:-6];w=bpy.data.objects[pre+'.louver.0'].data.vertices
  width=max(v.co.x for v in w)-min(v.co.x for v in w);sign=-1 if lower else 1;module='design_services';tag='design.'+pre[4:]
  pivots=[bpy.data.objects[pre+'.louver.pivot.'+str(k)] for k in range(9)]
  x=width/2+5.5
  for k,piv in enumerate(pivots):
   y=piv.location.y
   rod(tag+'.shaft.%d'%k,(width/2-2,y,sign*4),(x+1,y,sign*4),1.2,S,module,root)
   box(tag+'.crank.%d'%k,(x,y,sign*6),(2.4,2.4,5.4),G,module,root,.3)
  y0=pivots[0].location.y;y1=pivots[-1].location.y
  box(tag+'.link',(x,(y0+y1)/2,sign*8.5),(2,y1-y0+3,2),S,module,root,.25)
  # Single connected linkage assembly: retain evaluated crank and tie-bar geometry.
  bpy.context.view_layer.update();parts=[o for o in bpy.data.objects if o.name.startswith(tag+'.crank.') or o.name==tag+'.link'];verts=[];faces=[];indices=[];mats=[]
  for part in parts:
   ev=part.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();xf=root.matrix_world.inverted()@ev.matrix_world;offset=len(verts);verts.extend(xf@v.co for v in me.vertices)
   for poly in me.polygons:
    faces.append([offset+k for k in poly.vertices]);material=me.materials[poly.material_index]
    if material not in mats:mats.append(material)
    indices.append(mats.index(material))
   ev.to_mesh_clear()
  ob=mesh(tag+'.linkage',verts,faces,None,module);ob.parent=root
  for material in mats:ob.data.materials.append(material)
  for poly,mi in zip(ob.data.polygons,indices):poly.material_index=mi
  for part in parts:bpy.data.objects.remove(part,do_unlink=True)
  box(tag+'.gearbox',(x-2,0,sign*6),(9,13,9),P,module,root,.8)
  brace(tag+'.support',(width/2+2,0,sign*3),(x,0,sign*6),4,D,module,root)
# Reference cameras are unchanged. New cameras provide predictable design views.
for n,loc,target,scale in [('laser',(265,-1120,200),(0,-777,45),380),('turret',(-850,-575,350),(-633,-325,207),310),('radiator',(425,-490,360),(310,-330,178),150),('service',(320,-470,-245),(216,-330,-118),170),('drive',(670,-1020,-260),(360,-671,-96),400),('laser_inside',(-225,-1090,-100),(0,-785,35),385)]:
 camera('V07_'+n,loc,target,scale).data.clip_start=2
bpy.context.view_layer.update()
tri=0;manifest=[]
for o in bpy.data.objects:
 bounds=None
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles)
  pts=[e.matrix_world@v.co for v in m.vertices];bounds=[[min(p[k] for p in pts) for k in range(3)],[max(p[k] for p in pts) for k in range(3)]];e.to_mesh_clear()
 manifest.append({'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module'),'parent':o.parent.name if o.parent else None,'type':o.type,'bounds_world':bounds,'protected':not o.name.startswith(('design.','V07_'))})
new=[o for o in bpy.data.objects if o.name.startswith('design.')]
for o in new:o['status']='STATIC_DESIGN_PROPOSAL_NOT_ANIMATED'
(RUN/'data/scene_manifest.json').write_text(json.dumps({'objects':manifest,'interface_version':'v07-draft-1','freeze_status':'pending_user_design_review'},indent=2))
(RUN/'data/connections.json').write_text(json.dumps(connections,indent=2))
bpy.context.scene.camera=bpy.data.objects['V06_stern']
save(RUN/'workfiles/mechanical_design_candidate.blend')
(RUN/'data/build_stats.json').write_text(json.dumps({'objects':len(bpy.data.objects),'new_objects':len(new),'triangles':tri,'seconds':time.monotonic()-t,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
s=json.loads((RUN/'data/state.json').read_text());s.update(status='candidate_built',attempt_count=s['attempt_count']+1,candidate='workfiles/mechanical_design_candidate.blend',next_action='reopen static checks and render');(RUN/'data/state.json').write_text(json.dumps(s,indent=2))
print('DESIGN_BUILT',len(new),tri)
