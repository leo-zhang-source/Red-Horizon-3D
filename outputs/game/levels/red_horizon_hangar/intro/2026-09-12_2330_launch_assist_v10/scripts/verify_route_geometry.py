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
rows=[];samples=[]
def smooth(a,b,t):
 t=max(0,min(1,(t-a)/(b-a)));return t*t*(3-2*t)
for i in range(170):
 z=min(42.05,i*.25);height=.2+.8*smooth(4,10,z)
 tree=BVHTree.FromPolygons([p+Vector((0,height,z)) for p in av],af,all_triangles=True)
 hits=tree.overlap(world)
 if hits:rows.append({'height':height,'z':z,'pairs':sorted(set((an[i],en[j]) for i,j in hits))})
 samples.append([z,height])
# Test the nominal 13 x 7 m central door prism against actual static geometry.
lo=Vector((-6.5,.01,29.25));hi=Vector((6.5,7,30.55))
v=[Vector((x,y,z)) for x in [lo.x,hi.x] for y in [lo.y,hi.y] for z in [lo.z,hi.z]]
f=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
prism=BVHTree.FromPolygons(v,f,all_triangles=True)
door_hits=sorted(set(en[j] for _,j in prism.overlap(world)))
inside_names=set()
for face,name in zip(ef,en):
 if any(all(lo[k]<ev[vi][k]<hi[k] for k in range(3)) for vi in face):inside_names.add(name)
result={'samples':samples,'aircraft_world_intersections':rows,'door_surface_intrusions':door_hits,'door_interior_vertices':sorted(inside_names),'bounds':{'min':[-5.39029884338379,0,-5.30000019073486],'max':[5.39029884338379,4.64539241790771,6.19999980926514]},'lateral_margin_each_m':6.5-5.39029884338379,'aircraft_roof_margin_m':7-5.64539241790771,'camera_roof_margin_m':7-6.4-.25}
(B/'data/route_final_geometry.json').write_text(json.dumps(result,indent=2))
print({k:len(v) if isinstance(v,list) else v for k,v in result.items()})
assert not rows and not door_hits and not inside_names,'Flight path or nominal door corridor obstructed'
