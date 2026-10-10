"""Read only frozen numeric probe data; no Blender or scene access."""
from pathlib import Path
import json,math,hashlib
R=Path(__file__).resolve().parent.parent
data=json.loads((R/'data/source_geometry.json').read_text());probe=json.loads((R/'data/probe_result.json').read_text())
cells=probe['nominal_footprint']['cells'];g=data['geometries']['B16.core.contact.carrier.05']
cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def inside(poly,p):
 s=[cross(a,b,p) for a,b in zip(poly,poly[1:]+poly[:1])]
 return min(s)>=-1e-10 or max(s)<=1e-10
def segdist(p,a,b):
 dx=b[0]-a[0];dy=b[1]-a[1];d=dx*dx+dy*dy
 t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0
 return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
edges={}
for c in cells:
 for a,b in zip(c,c[1:]+c[:1]):
  key=tuple(sorted([tuple(round(x,10) for x in a),tuple(round(x,10) for x in b)]));edges.setdefault(key,[]).append([a,b])
boundary=[uses[0] for uses in edges.values() if len(uses)==1]
actual_points=sorted(set(tuple(p[:2]) for p in g['vertices']))
outside=[]
for p in actual_points:
 if not any(inside(c,p) for c in cells):outside.append({'xy':p,'distance_outside_nominal':min(segdist(p,a,b) for a,b in boundary)})
triangles=[]
for t in g['triangles']:
 q=[g['vertices'][i][:2] for i in t['v']]
 if abs(cross(*q))>1e-12:triangles.append(q)
missing=[]
for ei,(a,b) in enumerate(boundary):
 for j in range(65):
  p=[a[k]+j/64*(b[k]-a[k]) for k in range(2)]
  dist=0 if any(inside(t,p) for t in triangles) else min(segdist(p,x,y) for t in triangles for x,y in zip(t,t[1:]+t[:1]))
  missing.append({'nominal_edge':ei,'sample':j,'xy':p,'distance_to_actual_projection':dist})
summary={'source_probe_sha256':hashlib.sha256((R/'data/probe_result.json').read_bytes()).hexdigest(),'source_geometry_sha256':hashlib.sha256((R/'data/source_geometry.json').read_bytes()).hexdigest(),'area_disagreement':probe['actual_carrier_footprint'],'actual_unique_xy_vertices':len(actual_points),'actual_vertices_outside':len(outside),'max_actual_vertex_outward_distance':max(x['distance_outside_nominal'] for x in outside) if outside else 0,'max_sampled_nominal_boundary_distance':max(x['distance_to_actual_projection'] for x in missing),'nominal_boundary_edges':len(boundary),'nominal_boundary_samples':len(missing),'note':'Actual vertex outward test and65samples/nominal boundary edge; not an exact Hausdorff bound. No geometry adjusted. Disagreement is separate from source graph feasibility.','outside_vertices':outside,'nominal_boundary_samples_raw':missing}
(R/'data/footprint_difference.json').write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k not in ['outside_vertices','nominal_boundary_samples_raw']}))
