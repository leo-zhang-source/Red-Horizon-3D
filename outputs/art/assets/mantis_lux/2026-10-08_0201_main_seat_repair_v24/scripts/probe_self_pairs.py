"""Fixed candidate read-only extraction of flagged actual triangles and shared topology."""
from pathlib import Path
import bpy,sys,json,hashlib,math
sys.path.insert(0,str(Path(__file__).parent));from check_geometry_math_v2 import intersection_points
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
C=json.loads((RUN/'data/check_correction1_v2.json').read_text());candidate=Path(bpy.data.filepath);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==C['sha256']
meshes={}
for name in ['B14.laser.fitted_plinth','B14.laser.bearing','B14.laser.bearing_inlay']:
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();meshes[name]={'vertices':[list(e.matrix_world@v.co) for v in m.vertices],'triangles':[list(t.vertices) for t in m.loop_triangles]};e.to_mesh_clear()
from mathutils import Vector
D=meshes['B14.laser.fitted_plinth'];pairs=[]
def dist_segment(p,a,b):
 ab=[b[i]-a[i] for i in range(3)];t=sum((p[i]-a[i])*ab[i] for i in range(3))/sum(v*v for v in ab);t=max(0,min(1,t));return math.sqrt(sum((p[i]-a[i]-t*ab[i])**2 for i in range(3)))
for rec in C['support_self_intersection']:
 if rec['name']!='B14.laser.fitted_plinth':continue
 for a,b in rec['nonadjacent_triangle_intersections']:
  ia,ib=D['triangles'][a],D['triangles'][b];va=[D['vertices'][i] for i in ia];vb=[D['vertices'][i] for i in ib];common=sorted(set(ia)&set(ib));shared=[D['vertices'][i] for i in common];oldpoints=[list(p) for p in intersection_points([Vector(v) for v in va],[Vector(v) for v in vb])];distances=[]
  for p in oldpoints:
   dd={'point':p,'distances_to_common_vertices':[math.dist(p,v) for v in shared]}
   if len(shared)==2:dd['distance_to_common_edge']=dist_segment(p,*shared)
   distances.append(dd)
  pairs.append({'triangle_indices':[a,b],'vertex_indices':[ia,ib],'world_coordinates':[va,vb],'shared_vertex_indices':common,'shared_coordinates':shared,'original_float32_intersection_points':distances})
out={'candidate':C['candidate'],'sha256':C['sha256'],'source_check_sha256':hashlib.sha256((RUN/'data/check_correction1_v2.json').read_bytes()).hexdigest(),'pairs':pairs,'meshes':meshes,'precision_note':'World coordinates are actual evaluated float32 values emitted by Blender. Independent high-precision analysis can treat these exact binary values as input; no new model or numerical tolerance changed.'}
(RUN/'data/self_pair_geometry.json').write_text(json.dumps(out,indent=2));print(json.dumps({'candidate':out['candidate'],'sha256':out['sha256'],'pairs':pairs},indent=2));assert hashlib.sha256(candidate.read_bytes()).hexdigest()==C['sha256']
