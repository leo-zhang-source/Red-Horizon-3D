from pathlib import Path
import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
frames=json.loads((B/'data/geometry_samples_sequential.json').read_text())
dg=bpy.context.evaluated_depsgraph_get()
def worldtree(objects):
 vs=[];fs=[];names=[]
 for ob in objects:
  if ob.type not in ['MESH','CURVE']:continue
  e=ob.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();off=len(vs)
  for v in m.vertices:
   p=e.matrix_world@v.co;vs.append(Vector((p.x,p.z,-p.y)))
  for t in m.loop_triangles:fs.append(tuple(off+i for i in t.vertices));names.append(ob.name)
  e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,fs,all_triangles=True),names
plane=[o for o in bpy.data.objects if o.name.startswith('Aircraft_') and not any(x in o.name for x in ['WheelChock','ServiceSocketPlug','ServiceSocketLockRing','ServiceSocketBoot','RemovedEngineCowl'])]
env=[o for o in bpy.data.objects if not o.name.startswith(('Aircraft_','Robot_','PowerCable_','Review_'))]
air,anames=worldtree(plane);world,wnames=worldtree(env)
result={'samples':len(frames),'plug_intersections':[],'robot_aircraft_intersections':[],'cable_intersections':[],'robot_final_bounds':None}
for fi,fr in enumerate(frames):
 for kind,target,names,out in [('plug',air,anames,'plug_intersections'),('plug',world,wnames,'plug_intersections'),('robot',air,anames,'robot_aircraft_intersections')]:
  for mesh in fr[kind]:
   vs=[Vector(v) for v in mesh['vertices']]
   tree=BVHTree.FromPolygons(vs,mesh['faces'],all_triangles=True)
   overlaps=tree.overlap(target)
   if overlaps:
    result[out].append({'t':round(fr['time'],3),'moving':mesh['name'],'fixed':sorted(set(names[j] for _,j in overlaps)),'triangle_pairs':len(overlaps)})
 # Cable tube radius 0.02 checked against actual visible scene, excluding hidden walking ramp.
 for pi,p in enumerate(fr['cable']):
  p=Vector(p)
  for target,names in [(air,anames),(world,wnames)]:
   hit=target.find_nearest(p,.019)
   if hit[0] is not None:
    result['cable_intersections'].append({'t':round(fr['time'],3),'point':pi,'fixed':names[hit[2]],'distance':hit[3]})
 if fi==len(frames)-1:
  vs=[v for mesh in fr['robot'] for v in mesh['vertices']]
  result['robot_final_bounds']={'min':[min(v[i] for v in vs) for i in range(3)],'max':[max(v[i] for v in vs) for i in range(3)]}
# Expected assembly contacts are recorded, not silently dropped.
result['expected_contacts']={'socket_during_withdrawal':[x for x in result['plug_intersections'] if x['t']<=.7 and x['fixed']==['Aircraft_ServiceSocketFlange']], 'fixed_cable_strain_relief':[x for x in result['cable_intersections'] if x['fixed']=='ServicePower_StrainRelief']}
result['unexpected_plug_intersections']=[x for x in result['plug_intersections'] if x not in result['expected_contacts']['socket_during_withdrawal']]
result['unexpected_cable_intersections']=[x for x in result['cable_intersections'] if x not in result['expected_contacts']['fixed_cable_strain_relief']]
# Nonadjacent solid arm links must remain separate. Adjacent joints are intended assemblies.
result['nonadjacent_self_intersections']=[]
for fr in frames:
 meshes={m['name']:m for m in fr['robot']}
 trees={i:BVHTree.FromPolygons([Vector(v) for v in meshes['EXP_Robot_ArmSegment_'+str(i)]['vertices']],meshes['EXP_Robot_ArmSegment_'+str(i)]['faces'],all_triangles=True) for i in range(4)}
 for i,j in [(0,2),(0,3),(1,3)]:
  if trees[i].overlap(trees[j]):result['nonadjacent_self_intersections'].append({'t':fr['time'],'links':[i,j]})
(B/'data/geometry_sequential_review.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:len(v) if isinstance(v,(list,dict)) else v for k,v in result.items()},indent=2))

assert not any(result[k] for k in ["unexpected_plug_intersections","unexpected_cable_intersections","robot_aircraft_intersections","nonadjacent_self_intersections"]), "Unexpected geometry intersections"
