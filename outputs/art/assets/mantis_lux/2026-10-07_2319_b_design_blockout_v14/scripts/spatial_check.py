import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from scene_records import *
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
def bvh(objects):
 vs=[];fs=[]
 for o in objects:
  if o.type!='MESH':continue
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();base=len(vs);vs.extend([o.matrix_world@v.co for v in m.vertices]);fs.extend([tuple(base+i for i in t.vertices) for t in m.loop_triangles]);e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,fs,all_triangles=True)
static=[o for o in bpy.data.objects if o.name in ['hull.upper','hull.lower'] or o.get('module') in ['armor','fin','spine','core','propulsion','ext_entry']]
scene=bvh(static);poses=[]
for label in ['laser','turret0','turret1']:
 yaw=bpy.data.objects['B14.'+label+'.yaw'];pitch=bpy.data.objects['B14.'+label+'.pitch'];bodies=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==pitch]
 for yd in [-25,0,25]:
  for pd in [0,20]:
   yaw.rotation_euler.z=math.radians(yd);pitch.rotation_euler.x=-math.radians(pd);bpy.context.view_layer.update();pairs=scene.overlap(bvh(bodies));poses.append({'weapon':label,'yaw_deg':yd,'elevation_deg':pd,'intersection_triangle_pairs':len(pairs)})
 yaw.rotation_euler.z=0;pitch.rotation_euler.x=0
bpy.context.view_layer.update()
exhaust=[]
for s in [-1,1]:
 for dx in [-65,0,65]:
  for dz in [-12,0,12]:
   hit=scene.ray_cast(Vector((s*360+dx,-818,11+dz)),Vector((0,-1,0)),500)
   exhaust.append({'side':s,'x_offset':dx,'z_offset':dz,'blocked':hit[0] is not None})
# Existing entry approach corridor x150..210, y-950..-810, z-22..15.
entry=[]
for o in bpy.data.objects:
 if not o.name.startswith('B14.') or o.type!='MESH':continue
 lo,hi=bbox(o)
 if all(hi[i]>[150,-950,-22][i] and lo[i]<[210,-810,15][i] for i in range(3)):entry.append(o.name)
contacts=[]
for label in ['laser','turret0','turret1']:
 o=bpy.data.objects['B14.'+label+'.fitted_plinth'];h=bpy.data.objects['hull.upper'];gaps=[]
 for v in o.data.vertices:
  p=o.matrix_world@v.co
  ok,q,no,ix=h.ray_cast(Vector((p.x,p.y,2000)),Vector((0,0,-1)))
  if ok:gaps.append(p.z-q.z)
 contacts.append({'weapon':label,'min_surface_gap_m':min(gaps),'max_surface_gap_m':max(gaps)})
report={'poses':poses,'all_pose_collision_free':all(p['intersection_triangle_pairs']==0 for p in poses),'exhaust_rays':exhaust,'all_exhaust_clear':not any(p['blocked'] for p in exhaust),'entry_new_object_aabb_overlaps':entry,'plinth_surface_ranges':contacts,'scope':'18 static extreme/neutral poses against actual hull, armor, fin, spine, core, propulsion and entry geometry; no full swept motion/rig validation. Read-only temporary transforms, no blend saved.'}
(RUN/'data/spatial_check_r3.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
