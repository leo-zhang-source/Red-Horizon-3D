from pathlib import Path
import json,sys,math,hashlib
sys.dont_write_bytecode=True
from proposal_geometry import *
import decimal_predicates as E
import numpy as np
D=json.loads((RUN/'data/full_actual_geometry.json').read_text());a=proposed(D)['B14.laser.fitted_plinth'];report=[]
for name in ['B14.spine.stern','B14.spine.inlay.stern','hull.upper']:
 b=mesh_tri(D['current'][name]);aa=np.asarray(a);bb=np.asarray(b);al,ah=aa.min(axis=1),aa.max(axis=1);bl,bh=bb.min(axis=1),bb.max(axis=1)
 ix,jx=np.where(np.all(al[:,None,:]<=bh[None,:,:]+1e-7,axis=2)&np.all(bl[None,:,:]<=ah[:,None,:]+1e-7,axis=2));hits=[];degenerate=[]
 with E.localcontext() as ctx:
  ctx.prec=80
  for i,j in zip(ix,jx):
   ta,tb=[E.V(v) for v in a[i]],[E.V(v) for v in b[j]];na,nb=E.normal(ta),E.normal(tb)
   if E.dot(na,na)<E.Decimal('1e-30') or E.dot(nb,nb)<E.Decimal('1e-30'):
    degenerate.append([int(i),int(j)]);continue
   points,coplanar,area,_,_=E.triangle_intersection(ta,tb)
   if points:hits.append({'proposed_triangle':int(i),'neighbor_triangle':int(j),'points':[[float(x) for x in p] for p in points],'coplanar':coplanar,'coplanar_area':float(area)})
 points=[p for h in hits for p in h['points']];bounds=[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]] if points else None
 report.append({'neighbor':name,'AABB_pairs':len(ix),'exact_intersecting_pairs':len(hits),'intersection_bounds':bounds,'numerical_degenerate_pairs':degenerate,'intersections':hits})
# Geometry immersion at protected spine vertices: actual coordinates vs seat lower/upper planes.
from proposal_geometry import S,evalp
inside=lambda p,c:all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=-1e-7 for a,b in zip(c['polygon'],c['polygon'][1:]+c['polygon'][:1]))
for r in report[:2]:
 absorbed=[]
 for i,p in enumerate(D['current'][r['neighbor']]['vertices']):
  cells=[c for c in S['cells'] if inside(p,c)]
  if not cells:continue
  lower=max(evalp(c['bottom_plane'],p) for c in cells);upper=max(evalp(c['top_plane'],p) for c in cells)
  if lower+1e-5<p[2]<upper-1e-5:absorbed.append({'vertex':i,'point':p,'vertical_depth_below_top':upper-p[2],'above_lower':p[2]-lower})
 r['protected_vertices_strictly_inside_seat']=absorbed;r['maximum_vertex_depth_below_top']=max((p['vertical_depth_below_top'] for p in absorbed),default=0)
result={'method':'independent Decimal80 predicates on all AABB pairs for three flagged neighbors; no normal/tolerance weakening','parameters_sha256':hashlib.sha256((RUN/'data/proposed_parameters.json').read_bytes()).hexdigest(),'objects':report,'conclusion':'single proposed fixed seat conflicts with protected stern spine; no model release','scope':'actual data + analytical planes only; numerical sliver flags distinguished; not actual Blender topology verification'}
(RUN/'data/precise_conflict_diagnosis.json').write_text(json.dumps(result,indent=2));print(json.dumps([{k:v for k,v in r.items() if k not in ['intersections','protected_vertices_strictly_inside_seat','numerical_degenerate_pairs']} for r in report],indent=2))
