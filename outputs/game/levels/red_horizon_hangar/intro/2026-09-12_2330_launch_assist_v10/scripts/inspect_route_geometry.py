from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
ref=json.loads((ROOT/'godot_project/场景/机库开场3D/data/v11_reference.json').read_text())
assign=ref['assignments'];dg=bpy.context.evaluated_depsgraph_get()
def geometry(objects):
 vs=[];fs=[];names=[]
 for ob in objects:
  if ob.type not in ['MESH','CURVE']:continue
  e=ob.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();offset=len(vs)
  for v in m.vertices:
   p=e.matrix_world@v.co;vs.append(Vector((p.x,p.z,-p.y)))
  for t in m.loop_triangles:fs.append(tuple(offset+i for i in t.vertices));names.append(ob.name)
  e.to_mesh_clear()
 return vs,fs,names
av,af,an=geometry([o for o in bpy.data.objects if assign.get(o.name)=='Aircraft_Root_Gameplay'])
ev,ef,en=geometry([o for o in bpy.data.objects if assign.get(o.name) in ['Hangar_Static_Root','Maintenance_Root']])
world=BVHTree.FromPolygons(ev,ef,all_triangles=True)
rows=[]
for height in [0.0,.35,.5,.65,1.0]:
 for z in [0,.5,1,1.5,2,18.5,19,19.5,20,20.5,21,25,30,35,40,41,42,43,44,45,46]:
  tree=BVHTree.FromPolygons([p+Vector((0,height,z)) for p in av],af,all_triangles=True)
  hits=tree.overlap(world)
  if hits:rows.append({'height':height,'z':z,'pairs':sorted(set((an[i],en[j]) for i,j in hits))})
(B/'data/route_geometry.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
