import bpy,json,math,itertools
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri
B=Path(__file__).resolve().parents[1];P=next(p for p in B.parents if (p/'AGENTS.md').is_file())
bpy.ops.wm.open_mainfile(filepath=str(B/'backups/v08_frozen_input.blend'))
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();vs=[e.matrix_world@v.co for v in m.vertices];ps=[list(t.vertices) for t in m.loop_triangles];e.to_mesh_clear();return vs,ps,BVHTree.FromPolygons(vs,ps,all_triangles=True)
def inter(a,b):
 av,ap,at=geom(a);bv,bp,bt=geom(b);pts=[]
 for i,j in at.overlap(bt):
  ts=[[av[v] for v in ap[i]],[bv[v] for v in bp[j]]]
  for t,u in [ts,ts[::-1]]:
   for k in range(3):
    d=t[(k+1)%3]-t[k];h=intersect_ray_tri(*u,d,t[k],True)
    if h is not None and (h-t[k]).dot(d)>=-1e-7 and (h-t[k]).length<=d.length+1e-6:pts.append(h)
 return pts
results=[]
for angle in [30,35,40,45,50]:
 bpy.data.objects['CTRL_Robot_02_BasePitch'].rotation_euler.y=math.radians(angle);bpy.context.view_layer.update()
 for n in ['Robot_RotaryBase','Robot_Base_SlewRing']:
  pts=inter(bpy.data.objects['Robot_ArmSegment_0'],bpy.data.objects[n]);r={'base_pitch':angle,'pair':['Robot_ArmSegment_0',n],'intersection_points':len(pts)}
  if pts:
   r.update(min=[min(v[k] for v in pts) for k in range(3)],max=[max(v[k] for v in pts) for k in range(3)],max_pivot_radius=max(math.hypot(v.x-6.8,v.z-1) for v in pts),max_axis_offset=max(abs(v.y-3.7) for v in pts))
  results.append(r)
(B/'data/base_intersection_detail.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
# Save three clearly labeled candidates even if rejected, retaining full scene.
for i,angles in enumerate([(40,-30,-40,-70),(45,-25,-35,-65),(50,-20,-30,-60)],1):
 for n,a in zip(['02_BasePitch','03_Shoulder','04_Elbow','05_Wrist'],angles):bpy.data.objects['CTRL_Robot_'+n].rotation_euler.y=math.radians(a)
 bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(B/f'workfiles/RobotArm_v09_candidate_{i:02}.blend'))
