"""Hand-authored known algebra and schema controls only. No production data loading."""
from pathlib import Path
import ast,json
from exact_math import *
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
checks=[]
def require(ok,name):
 assert ok,name
 checks.append(name)
for p in sorted((R/'scripts').glob('*.py')):ast.parse(p.read_text(),filename=str(p))
checks.append('all_scripts_AST')
# All constants below are hand-authored exact algebra controls; no production coordinates or files are read.
a,b,c=(Q(0),Q(0)),(Q(2),Q(0)),(Q(0),Q(2));tri=[a,b,c]
require(area(tri)==2,'signed_area_known_triangle')
require(intersections((Q(0),Q(0)),(Q(2),Q(2)),(Q(0),Q(2)),(Q(2),Q(0)))==[(Q(1),Q(1))],'exact_segment_crossing')
require(barycentric((Q(1,2),Q(1,2)),tri)==(Q(1,2),Q(1,4),Q(1,4)),'affine_barycentric')
require(area(clip_linear(tri,(Q(1),Q(0),Q(-1))))==Q(1,2),'closed_halfplane_known_area')
require(sum(area(t) for t in triangles([(Q(0),Q(0)),(Q(2),Q(0)),(Q(2),Q(2)),(Q(0),Q(2))]))==4,'ear_known_square')
require(sum(area(t) for t in convex_subtract(tri,[(Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(1))]))==Q(3,2),'convex_difference_known_area')
require(plane([(Q(0),Q(0),Q(1)),(Q(1),Q(0),Q(3)),(Q(0),Q(1),Q(4))])==(Q(2),Q(3),Q(1)),'affine_plane_coefficients')
require(upper_sqrt(Q(2))**2>=2 and upper_sqrt(Q(4))==2,'rational_upper_sqrt')
require(b32(Q(1))==1 and bithex(Q(1),32)=='3f800000','float32_nearest_exact_one')
t0=[(Q(0),Q(0),Q(0)),(Q(2),Q(0),Q(0)),(Q(0),Q(2),Q(0))];t1=[(x,y,z+1) for x,y,z in t0]
require(triangle_intersection(t0,t1)==[],'parallel_triangles_no_intersection')
require(triangle_distance(t0,t1)[0]==1,'parallel_triangle_distance')
require(point_triangle_distance((Q(1,2),Q(1,2),Q(2)),t0)[0]==4,'point_face_distance')
records=[];leaves=[];boxes={0:((Q(0),Q(1)),),1:((Q(0),Q(1)),),2:((Q(2),Q(3)),)}
pair_tree([0,1,2],[0,1,2],boxes,boxes,records.append,lambda i,j:leaves.append((i,j)),lambda *x:None,'known',True)
require(leaves==[(0,1)],'pair_tree_upper_triangle_and_bbox')
require(any(r['kind']=='excluded' for r in records),'pair_tree_exclusion_certificate')
schema=json.loads((R/'data/schema.json').read_text());params=json.loads((R/'data/parameters.json').read_text())
require(schema['amendments']['internal_attachment_branch']['exterior_face_id']=='must be null','internal_not_exterior_schema')
require(schema['amendments']['simulated_error']['Eeval_upper'] is None and schema['amendments']['simulated_error']['actual_upper'] is None,'actual_error_null_schema')
require(schema['amendments']['declared_roles']['offsets_Q']==[['1','4'],['13','4']],'declared_exact_roles_schema')
require(schema['amendments']['expected_M']['self_signed_from_K'] is False,'independent_expected_M_schema')
require(params['limits']['proof_triangles']==100000 and params['limits']['pair_limit']==2000000,'fixed_capacity_schema')
require(not (R/'data/execution_started.json').exists(),'no_production_execution_marker')
result={'status':'passed','checks':checks,'count':len(checks),'production_data_read':False,'production_geometry_executions':0,'model_executions':0,'scope':'AST, hand-authored known algebra, metadata schema only; not production feasibility'}
(R/'data/static_controls.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
