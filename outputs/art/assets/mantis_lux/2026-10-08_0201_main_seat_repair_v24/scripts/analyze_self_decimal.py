"""Independent Decimal80 predicates on exact exported Blender float coordinates."""
from pathlib import Path
import json,math,hashlib
from decimal import Decimal,localcontext
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
D=json.loads((RUN/'data/self_pair_geometry.json').read_text());EPS=Decimal('1e-55');V=lambda p:tuple(Decimal.from_float(float(x)) for x in p)
add=lambda a,b:tuple(x+y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));mul=lambda a,t:tuple(x*t for x in a);dot=lambda a,b:sum(x*y for x,y in zip(a,b));cross=lambda a,b:(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);normal=lambda t:cross(sub(t[1],t[0]),sub(t[2],t[0]))
def inside(p,t):
 n=normal(t);return all(dot(cross(sub(b,a),sub(p,a)),n)>=-EPS for a,b in zip(t,t[1:]+t[:1]))
def signed(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2
ccw=lambda p:p if signed(p)>=0 else list(reversed(p))
def clip(p,q):
 for a,b in zip(q,q[1:]+q[:1]):
  f=lambda x:(b[0]-a[0])*(x[1]-a[1])-(b[1]-a[1])*(x[0]-a[0]);out=[]
  for u,v in zip(p,p[1:]+p[:1]):
   du,dv=f(u),f(v)
   if du>=-EPS:out.append(u)
   if (du<0)!=(dv<0):out.append(tuple(u[k]+(v[k]-u[k])*du/(du-dv) for k in [0,1]))
  p=out
  if not p:break
 return p

def triangle_intersection(a,b):
 na,nb=normal(a),normal(b);da=[dot(nb,sub(p,b[0])) for p in a];db=[dot(na,sub(p,a[0])) for p in b];points=[];coplanar=all(abs(x)<=EPS for x in da+db);area=Decimal(0)
 if coplanar:
  axis=max(range(3),key=lambda i:abs(na[i]));dims=[i for i in range(3) if i!=axis];pa=ccw([tuple(v[i] for i in dims) for v in a]);pb=ccw([tuple(v[i] for i in dims) for v in b]);poly=clip(pa,pb)
  for q in poly:
   p=[Decimal(0)]*3;p[dims[0]],p[dims[1]]=q;p[axis]=(dot(na,a[0])-sum(na[i]*p[i] for i in dims))/na[axis];points.append(tuple(p))
  if len(poly)>=3:area=abs(signed(poly))*dot(na,na).sqrt()/abs(na[axis])
 else:
  for t,u,n in [(a,b,nb),(b,a,na)]:
   for p,q in zip(t,t[1:]+t[:1]):
    dp,dq=dot(n,sub(p,u[0])),dot(n,sub(q,u[0]))
    if abs(dp)<=EPS and inside(p,u):points.append(p)
    if dp*dq<0:
     x=add(p,mul(sub(q,p),dp/(dp-dq)))
     if inside(x,u):points.append(x)
 unique=[]
 for p in points:
  if not any(max(abs(x-y) for x,y in zip(p,q))<=EPS for q in unique):unique.append(p)
 return unique,coplanar,area,da,db

def distance_common(p,shared):
 if not shared:return None
 ds=[dot(sub(p,q),sub(p,q)).sqrt() for q in shared]
 if len(shared)==2:
  a,b=shared;v=sub(b,a);t=max(Decimal(0),min(Decimal(1),dot(sub(p,a),v)/dot(v,v)));ds.append(dot(sub(p,add(a,mul(v,t))),sub(p,add(a,mul(v,t)))).sqrt())
 return min(ds)

with localcontext() as ctx:
 ctx.prec=80;cases=[]
 for record in D['pairs']:
  a,b=[tuple(V(p) for p in t) for t in record['world_coordinates']];points,coplanar,area,da,db=triangle_intersection(a,b);shared=[V(p) for p in record['shared_coordinates']];dist=[distance_common(p,shared) for p in points];illegal=[float(d) if d is not None else None for d in dist if d is None or d>EPS];na,nb=normal(a),normal(b)
  oldplane=[]
  for rec in record['original_float32_intersection_points']:
   p=V(rec['point']);oldplane.append({'point':rec['point'],'signed_distance_to_A_m':float(dot(na,sub(p,a[0]))/dot(na,na).sqrt()),'signed_distance_to_B_m':float(dot(nb,sub(p,b[0]))/dot(nb,nb).sqrt())})
  cases.append({'triangle_indices':record['triangle_indices'],'shared_vertex_indices':record['shared_vertex_indices'],'actual_input_coordinates':record['world_coordinates'],'exact_input_plane_numerators_A_to_B':[str(x) for x in da],'exact_input_plane_numerators_B_to_A':[str(x) for x in db],'coplanar_exact':coplanar,'intersection_points_decimal':[[str(x) for x in p] for p in points],'intersection_points_float':[[float(x) for x in p] for p in points],'actual_coplanar_overlap_area_m2':float(area),'distance_to_shared_topology':[str(d) if d is not None else None for d in dist],'illegal_beyond_shared_topology':bool(illegal) or area>EPS,'original_report_points_plane_distances':oldplane})
 # Independent actual AABB candidates for bearing/inlay near-coplanar overlap.
 meshes=D['meshes'];a=meshes['B14.laser.bearing'];b=meshes['B14.laser.bearing_inlay'];precision=Decimal.from_float(json.loads((RUN/'data/check_correction1_v2.json').read_text())['contact_domain']['penetration_precision_m']);tris=[]
 for d in [a,b]:
  data=[]
  for ids in d['triangles']:
   t=tuple(V(d['vertices'][i]) for i in ids);n=normal(t);norm=dot(n,n).sqrt();bb=([min(v[k] for v in t) for k in range(3)],[max(v[k] for v in t) for k in range(3)]);data.append((t,n,norm,bb))
  tris.append(data)
 areas={'top':Decimal(0),'outer':Decimal(0)};counts={'aabb_candidates':0,'near_coplanar_pairs':0};maxsep=Decimal(0)
 for a,na,la,(amin,amax) in tris[0]:
  for b,nb,lb,(bmin,bmax) in tris[1]:
   if not all(amin[k]<=bmax[k]+precision and bmin[k]<=amax[k]+precision for k in range(3)):continue
   counts['aabb_candidates']+=1
   if abs(abs(dot(na,nb)/(la*lb))-1)>Decimal('1e-8'):continue
   sep=max([abs(dot(na,sub(v,a[0])))/la for v in b]+[abs(dot(nb,sub(v,b[0])))/lb for v in a])
   if sep>precision:continue
   ax=max(range(3),key=lambda i:abs(na[i]));ds=[i for i in range(3) if i!=ax];poly=clip(ccw([tuple(v[i] for i in ds) for v in a]),ccw([tuple(v[i] for i in ds) for v in b]))
   if len(poly)<3 or abs(signed(poly))<=EPS:continue
   counts['near_coplanar_pairs']+=1;maxsep=max(maxsep,sep);ar=abs(signed(poly))*la/abs(na[ax]);kind='top' if abs(na[2]/la)>Decimal('.9') else 'outer';areas[kind]+=ar
 out={'candidate_sha256':D['sha256'],'input_geometry_sha256':hashlib.sha256((RUN/'data/self_pair_geometry.json').read_bytes()).hexdigest(),'arithmetic':'Decimal80 on exact binary floats from actual evaluated candidate; predicate rounding EPS1e-55, no relaxed geometric tolerance','cases':cases,'coplanar_inset_independent':{'candidate_method':'actual triangle pair AABB, no BVH dependency',**counts,'plane_distance_numeric_bound_m':float(precision),'max_pair_plane_distance_m':float(maxsep),'projected_surface_areas_m2':{k:float(v) for k,v in areas.items()},'risk':'Positive outer coincident/near-coincident material area is a real visibility/flicker risk; cannot infer absence from BVH zero candidates'},'status':'diagnostic only; original failed validation remains unchanged; no model mutation'}
(RUN/'data/self_pair_decimal_analysis.json').write_text(json.dumps(out,indent=2));print(json.dumps({'cases':[{'triangles':c['triangle_indices'],'shared':c['shared_vertex_indices'],'actual_intersection_points':c['intersection_points_float'],'coplanar_area':c['actual_coplanar_overlap_area_m2'],'illegal':c['illegal_beyond_shared_topology']} for c in cases],'inset':out['coplanar_inset_independent']},indent=2))
