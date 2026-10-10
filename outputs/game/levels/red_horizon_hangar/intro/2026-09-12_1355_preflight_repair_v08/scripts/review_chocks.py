from pathlib import Path
import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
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
frames=json.loads((B/'data/chock_sweep.json').read_text())
result={'samples':len(frames),'aircraft':[],'environment':[]}
for fr in frames:
 for mesh in fr['chocks']:
  tree=BVHTree.FromPolygons([Vector(v) for v in mesh['vertices']],mesh['faces'],all_triangles=True)
  for target,names,key in [(air,anames,'aircraft'),(world,wnames,'environment')]:
   hits=tree.overlap(target)
   if hits:result[key].append({'t':fr['t'],'mesh':mesh['name'],'fixed':sorted(set(names[j] for _,j in hits))})
(B/'data/chock_review.json').write_text(json.dumps(result,indent=2))
print({k:len(v) if isinstance(v,list) else v for k,v in result.items()})
assert not result['aircraft'], 'Wheel chocks cross aircraft'
