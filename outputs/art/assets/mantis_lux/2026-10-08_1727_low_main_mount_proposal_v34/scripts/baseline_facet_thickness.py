from pathlib import Path
import json,sys,collections,math
sys.dont_write_bytecode=True
import numpy as np
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
D=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());g=D['current']['B14.laser.fitted_plinth'];top=[];bottom=[]
for i,tri in enumerate(mesh_tri(g)):
 a,b,c=np.asarray(tri);n=np.cross(b-a,c-a)
 if abs(n[2])<1e-9:continue
 poly=[list(p[:2]) for p in tri]
 if M.signed(poly)<0:poly.reverse()
 row={'triangle':i,'polygon':poly,'plane':M.plane(tri),'bb':[min(p[0] for p in poly),min(p[1] for p in poly),max(p[0] for p in poly),max(p[1] for p in poly)]}
 (top if n[2]>0 else bottom).append(row)
rows=[];area=0;minthick=1e9;maxthick=-1
for a in top:
 for b in bottom:
  x,y=a['bb'],b['bb']
  if x[2]<y[0]-1e-7 or y[2]<x[0]-1e-7 or x[3]<y[1]-1e-7 or y[3]<x[1]-1e-7:continue
  poly=M.clip(a['polygon'],b['polygon'])
  if not poly:continue
  ar=M.area(poly);diff=[u-v for u,v in zip(a['plane'],b['plane'])];vv=[evalp(diff,p) for p in poly];area+=ar;minthick=min(minthick,min(vv));maxthick=max(maxthick,max(vv));rows.append({'top':a['triangle'],'bottom':b['triangle'],'area':ar,'thickness_range':[min(vv),max(vv)]})
# Coordinate identity is read-only bookkeeping, not a mesh weld/change.
h=D['current']['hull.upper'];unique={};ids=[]
for p in h['vertices']:
 k=tuple(p)
 if k not in unique:unique[k]=len(unique)
 ids.append(unique[k])
edges=collections.Counter(tuple(sorted((ids[a],ids[b]))) for tri in h['triangles'] for a,b in zip(tri,tri[1:]+tri[:1]) if ids[a]!=ids[b]);bad={k:v for k,v in edges.items() if v!=2}
out={'baseline_top_triangles':len(top),'baseline_bottom_triangles':len(bottom),'full_common_projected_area':area,'facet_pairs':len(rows),'full_piecewise_linear_vertical_thickness_range':[minthick,maxthick],'comparison_upper_bound':22.142,'new_proposal_max':S['summary']['thickness_range'][1],'baseline_all_nine_actual_vertex_max':json.loads((RUN/'data/baseline.json').read_text())['nine_body_overall_max_z'],'hull_upper_exact_coordinate_topology':{'original_vertices':len(h['vertices']),'unique_exact_world_coordinates':len(unique),'non_two_incidence_edges_after_exact_identity':len(bad),'closure':not bad,'note':'classification only, no geometry change or approximate coordinate welding'},'limits':['source hull not declared closed volume if edges remain; source height-field exclusion and surface certificates separate','baseline overlay covers actual top/bottom triangles, not just matching nominal parameters']}
(RUN/'data/baseline_facet_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert maxthick<=22.142 and abs(maxthick-22.14156723022461)<.0001
