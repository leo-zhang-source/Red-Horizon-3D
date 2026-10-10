import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
start=time.monotonic();src=json.loads((RUN/'data/input.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ROOT/src['path']))
removed=json.loads((RUN/'data/removal_targets.json').read_text())
for n in removed:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
bpy.context.view_layer.update()
hull=bpy.data.objects['hull.lower'];tree=BVHTree.FromPolygons([hull.matrix_world@v.co for v in hull.data.vertices],[list(p.vertices) for p in hull.data.polygons])
def bottom(x,y):
 hit=tree.ray_cast(Vector((x,y,-1000)),Vector((0,0,1)));assert hit[0] is not None,(x,y);return hit[0].z
P=bpy.data.materials['ext | Ceramic violet'];G=bpy.data.materials['ext | Brushed bronze'];D=bpy.data.materials['ext | Graphite'];S=bpy.data.materials['ext | Titanium'];C=bpy.data.materials['ext | Cyan signal']
module='next_propulsion';contacts=[]
def parent_world(o,p):
 bpy.context.view_layer.update();w=o.matrix_world.copy();o.parent=p;o.matrix_parent_inverse=p.matrix_world.inverted();o.matrix_world=w;return o
def yring(n,loc,ro,ri,depth,m,parent):
 o=ring(n,loc,ro,ri,depth,m,module,parent,48);o.rotation_euler.x=math.pi/2;return o
# Closed tapered hollow duct with profile rings; open at aft throat only, inner and outer surfaces joined.
def duct(n,profile,m,parent):
 N=48;v=[(r*math.cos(i*math.tau/N),y,r*math.sin(i*math.tau/N)) for y,r in profile for i in range(N)];f=[]
 for k in range(len(profile)):
  j=(k+1)%len(profile)
  for i in range(N):q=(i+1)%N;f.append((k*N+i,k*N+q,j*N+q,j*N+i))
 o=mesh(n,v,f,m,module,parent);o.matrix_parent_inverse=Matrix.Identity(4)
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();return o
for sign in [-1,1]:
 x=sign*360;y0=-520
 heights=[]
 for dx in [-32,0,32]:
  for yy in [-520,-565,-635,-710,-760]:
   hit=tree.ray_cast(Vector((x+dx,yy,-1000)),Vector((0,0,1)))
   if hit[0] is not None:heights.append(hit[0].z)
 assert heights
 z=min(heights)-38
 root=empty('next.drive.%d.mount'%sign,(x,y0,z),module);root.rotation_euler.z=math.pi;root['interface']='broad stern -Y exhaust; pointed bow +Y';root['exhaust_axis_world']='0,-1,0';root['assembly']='independent propulsion nacelle';bpy.context.view_layer.update()
 print('POD',sign,x,y0,z,heights)
 # Body shell with a recessed throat. local Y runs aft.
 duct('next.drive.%d.shell'%sign,[(0,21),(25,30),(165,30),(212,34),(218,34),(218,30),(205,29),(165,26),(25,26),(0,17)],P,root)
 # Closed fore bulkhead and luminous aft inner throat (recessed 45m).
 o=cyl('next.drive.%d.forward_bulkhead'%sign,(0,1,0),20,3,D,module,root,48);o.rotation_euler.x=math.pi/2
 o=cyl('next.drive.%d.throat'%sign,(0,172,0),23.5,3,C,module,root,48);o.rotation_euler.x=math.pi/2
 yring('next.drive.%d.nozzle_lip'%sign,(0,219,0),35,29,5,G,root)
 yring('next.drive.%d.inner_liner'%sign,(0,199,0),29.5,25,4,S,root)
 for j,yy in enumerate([35,58,81,104,127,150]):yring('next.drive.%d.heat_ring.%d'%(sign,j),(0,yy,0),32,29,3,G,root)
 # Petals are individual wedge-like sectors; pivot axis tangent to nozzle circumference.
 for j in range(12):
  a=j*math.tau/12;axis=Vector((-math.sin(a),0,math.cos(a)))
  pivot=empty('next.drive.%d.petal.%02d.pivot'%(sign,j),(30*math.cos(a),207,30*math.sin(a)),module,root);pivot['axis_local']=list(axis);pivot['range_deg']='0,12';pivot['motion_state']='prepared_only'
  n=5;vv=[]
  for yy,rr in [(207,30.5),(247,33),(207,33),(247,35.5)]:
   for k in range(n):q=a+(k/(n-1)-.5)*math.tau/12*.86;vv.append((rr*math.cos(q)-30*math.cos(a),yy-207,rr*math.sin(q)-30*math.sin(a)))
  ff=[]
  for k in range(n-1):ff.extend([(k,k+1,n+k+1,n+k),(2*n+k,3*n+k,3*n+k+1,2*n+k+1),(k,2*n+k,2*n+k+1,k+1),(n+k,n+k+1,3*n+k+1,3*n+k)])
  ff.extend([(0,n,3*n,2*n),(n-1,3*n-1,4*n-1,2*n-1)])
  o=mesh('next.drive.%d.petal.%02d.blade'%(sign,j),vv,ff,D,module,pivot);o.matrix_parent_inverse=Matrix.Identity(4)
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
  pin=cyl('next.drive.%d.petal.%02d.pin'%(sign,j),(0,0,0),2,9,S,module,pivot,12);pin.rotation_euler=axis.to_track_quat('Z','Y').to_euler()
 # Two broad fitted saddles transfer load into hull. Top vertices are actual hull attachment points.
 for j,yy in enumerate([-560,-680]):
  corners=[(x+dx,yy+dy) for dx,dy in [(-22,-12),(22,-12),(22,12),(-22,12)]];top=[(xx,y,bottom(xx,y)) for xx,y in corners];low=[(xx,y,z+22) for xx,y in corners]
  o=mesh('next.drive.%d.saddle.%d'%(sign,j),low+top,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],G,module);parent_world(o,root)
  for point in top:contacts.append({'object':o.name,'point':point})
  for side in [-1,1]:
   xx=x+side*19;h=bottom(xx,yy);o=beam('next.drive.%d.saddle.%d.strut.%d'%(sign,j,side),(xx,yy,z+17),(xx,yy,h-4),4,S,module);parent_world(o,root)
 # Service feed runs between saddles just above the body; attached to same rigid module.
 for side in [-1,1]:
  o=beam('next.drive.%d.feed.%d'%(sign,side),(x+side*20,-559,z+27),(x+side*20,-683,z+27),3,D,module);parent_world(o,root)
  for j,yy in enumerate([-583,-630,-662]):box('next.drive.%d.clamp.%d.%d'%(sign,side,j),(side*20,y0-yy,27),(8,4,5),S,module,root,.5)
 # Low-profile side access panels and independent cover pivot.
 for side in [-1,1]:
  cover=empty('next.drive.%d.cover.%d.pivot'%(sign,side),(side*30,94,0),module,root);cover['axis']='Y';cover['range_deg']='0,60'
  box('next.drive.%d.cover.%d'%(sign,side),(side*.8,0,0),(3,95,18),P,module,cover,1)
  box('next.drive.%d.status.%d'%(sign,side),(side*2.4,0,0),(1,24,2),C,module,cover,.3)
# Retain existing cameras; add a stern inspection view below the ship.
for name,loc,target,ortho in [('bow',(1800,2450,1300),(0,0,45),3200),('stern',(1850,-2600,1350),(0,-80,30),3200),('stern_belly',(1350,-2350,-1250),(0,-140,-40),3000),('drive_detail',(920,-1130,-380),(360,-640,-80),650),('side',(2100,-600,-420),(0,-150,-30),2600)]:
 camera('V06_'+name,loc,target,ortho).data.clip_start=2
bpy.context.scene.camera=bpy.data.objects['V06_bow'];bpy.context.view_layer.update()
manifest=[{'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module'),'type':o.type,'parent':o.parent.name if o.parent else None} for o in bpy.data.objects]
(RUN/'data/scene_manifest.json').write_text(json.dumps({'objects':manifest,'removed':removed},indent=2));(RUN/'data/contacts.json').write_text(json.dumps(contacts,indent=2))
tri=0
for o in bpy.data.objects:
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles);e.to_mesh_clear()
save(RUN/'workfiles/candidate.blend');(RUN/'data/build_stats.json').write_text(json.dumps({'objects':len(bpy.data.objects),'triangles':tri,'seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
s=json.loads((RUN/'data/state.json').read_text());s.update(status='candidate_built',candidate='workfiles/candidate.blend',attempt_count=s['attempt_count']+1,next_action='independent checks and image review');(RUN/'data/state.json').write_text(json.dumps(s,indent=2));print('BUILD_COMPLETE',len(removed),tri)
