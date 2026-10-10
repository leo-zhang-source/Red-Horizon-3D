"""Pure exact actual triangle-plane contact helpers; no candidate IO."""
from exact_source_math import *
def horizontal(d,z,up):
 vs=[point(v) for v in d['vertices']];out=[];want=Q(str(z))
 for ids in d['triangles']:
  tri=[vs[i] for i in ids];p=[v[:2] for v in tri];a=signed(p)
  if all(v[2]==want for v in tri) and a*(1 if up else -1)>0:out.append(ccw(p))
 return out

def contact(a,b):
 total=Q(0)
 for p in a:
  bp=bounds(p)
  for qpoly in b:
   if overlap(bp,bounds(qpoly)):total+=abs(signed(clip(p,qpoly)))
 return total

