"""Complete actual fixed plinth, independent AABB + Decimal80 intersection predicates."""
from decimal_triangle_math import *
import time
T=__import__('time').monotonic();geom=D['meshes']['B14.laser.fitted_plinth'];buckets={};boxes=[];pairs=set()
for i,ids in enumerate(geom['triangles']):
 vs=[geom['vertices'][k] for k in ids];lo=[min(p[k] for p in vs) for k in range(3)];hi=[max(p[k] for p in vs) for k in range(3)];boxes.append((lo,hi))
 for x in range(math.floor(lo[0]/5),math.floor(hi[0]/5)+1):
  for y in range(math.floor(lo[1]/5),math.floor(hi[1]/5)+1):
   for z in range(math.floor(lo[2]/5),math.floor(hi[2]/5)+1):
    key=(x,y,z)
    for j in buckets.get(key,[]):
     lj,hj=boxes[j]
     if all(lo[k]<=hj[k]+1e-7 and lj[k]<=hi[k]+1e-7 for k in range(3)):pairs.add((j,i))
    buckets.setdefault(key,[]).append(i)
with localcontext() as ctx:
 ctx.prec=80;vertices=[V(p) for p in geom['vertices']];triangles=[tuple(vertices[k] for k in ids) for ids in geom['triangles']];bad=[];legal=0;disjoint=0
 for ia,ib in sorted(pairs):
  points,coplanar,ar,da,db=triangle_intersection(triangles[ia],triangles[ib]);common=sorted(set(geom['triangles'][ia])&set(geom['triangles'][ib]));shared=[vertices[i] for i in common];dist=[distance_common(p,shared) for p in points];fail=ar>EPS or any(d is None or d>EPS for d in dist)
  if fail:bad.append({'triangles':[ia,ib],'shared_ids':common,'points':[[str(x) for x in p] for p in points],'area_m2':str(ar),'distance_to_shared':[str(d) if d is not None else None for d in dist]})
  elif points:legal+=1
  else:disjoint+=1
out={'candidate_sha256':D['sha256'],'input_geometry_sha256':hashlib.sha256((RUN/'data/self_pair_geometry.json').read_bytes()).hexdigest(),'method':'all actual plinth triangle AABBs in independent5m hash, then same Decimal80 exact-input predicates; no blanket shared-vertex/edge pair exclusion','triangles':len(geom['triangles']),'aabb_candidate_pairs':len(pairs),'legal_shared_topology_pairs':legal,'disjoint_pairs':disjoint,'illegal_pairs':bad,'passed':not bad,'seconds':__import__('time').monotonic()-T,'scope':'entire actual plinth only; other12 supports retain original author tests; original log22 and failure JSON unchanged; material coplanar risk remains'}
(RUN/'data/all_seat_decimal_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert out['passed'],'Exact whole-seat test failed; keep candidate and evidence unchanged'
