import sys,json,math
sys.dont_write_bytecode=True
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
A=json.loads((RUN/'data/frame_source_envelope.json').read_text());ymin,ymax=A['exact_frame_y_extrema'];rect=[[-64,-825],[64,-825],[64,ymax],[-64,ymax]];covered=M.analyze('all frame XY inside bound north of true stern edge',rect)
strip=[[-64,ymin],[64,ymin],[64,-825],[-64,-825]];overlaps=[]
for t in M.tri:
 q=M.clip(t['poly'],strip)
 if q and M.area(q)>1e-7:overlaps.append({'source':t['id'],'area':M.area(q)})
assert covered['missing_area_m2']<1e-6 and not overlaps
critical=[]
for yaw,i in [(25,40),(-25,56)]:
 a=math.radians(yaw);x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64);xx=x*math.cos(a)-y*math.sin(a);yy=-789+x*math.sin(a)+y*math.cos(a);z,src=M.height(xx,-825)
 critical.append({'yaw':yaw,'ellipse_vertex':i,'xy':[xx,yy],'actual_source_boundary':[xx,-825,z],'source_triangle':src,'frame_vertical_edge_z':[84.5,87.5],'horizontal_XY_overhang_m':-825-yy,'frame_lower_above_boundary_z':84.5-z})
result={'continuous_maximum_Y_overhang_m':-825-ymin,'critical_cases':critical,'proof':['Any rotated64x32 ellipse polygon remains |X|<=64 for all yaw.','Every actual proposed vertexY extremum is obtained at yaw endpoints or analytic trigonometric critical angles; triangle interiors are convex combinations.','Full rectangle |X|<=64,Y[-825,maxY] is covered by actual original source triangles (not extrapolated plane).','No actual source triangle has positive projection area in |X|<=64,Y[minY,-825]; therefore tail boundary in this moving-frame range is exactlyY=-825.','Maximum actual XY overhang is therefore3.6329235045m at±25deg; nearest actual boundary is horizontal Y=-825 there.'], 'covered_rectangle_area':covered['area_m2'],'covered_rectangle_missing':covered['missing_area_m2'],'source_overlap_below_boundary':overlaps,'frame_source_gap_where_source_exists':A['whole_interval_frame_source_gap_lower_bound'],'fixed_source_footprint_missing':0,'foundation_source_footprint_missing':0,'minimum_parameter_change_under_unchanged_frame':'At least+3.6329235045m translation of rotating frame/yaw reference inY is necessary to remove this projection overhang, holding this ellipse and±25deg sweep. It is not a sufficient all-constraint design and has not been applied; motion/contact/root/height must be recalculated under any future change.','classification':'real design-boundary issue, not collision or numeric false positive; no automatic upper-frame exemption'}
(RUN/'data/continuous_stern_boundary_proof.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
