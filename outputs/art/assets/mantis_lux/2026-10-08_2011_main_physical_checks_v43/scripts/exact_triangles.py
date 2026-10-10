"""Exact dyadic triangle SAT; integer arithmetic, no tiny-axis/contact tolerance."""
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def integer_pair(a,b):
 pairs=[[float(x).as_integer_ratio() for x in p] for p in list(a)+list(b)];den=max(d for p in pairs for _,d in p)
 points=[tuple(n*(den//d) for n,d in p) for p in pairs]
 return points[:3],points[3:],den

def triangle_relation(a,b):
 a,b,den=integer_pair(a,b);ea=[sub(a[(i+1)%3],a[i]) for i in range(3)];eb=[sub(b[(i+1)%3],b[i]) for i in range(3)];na=cross(ea[0],ea[1]);nb=cross(eb[0],eb[1])
 if na==(0,0,0) or nb==(0,0,0):return {'status':'unknown_degenerate'}
 axes=[na,nb]+[cross(x,y) for x in ea for y in eb]+[cross(x,na) for x in ea]+[cross(x,nb) for x in eb]
 for axis in axes:
  if axis==(0,0,0):continue
  pa=[dot(axis,v) for v in a];pb=[dot(axis,v) for v in b]
  if max(pa)<min(pb) or max(pb)<min(pa):return {'status':'separated','axis_integer':[str(x) for x in axis],'strict_gap_integer':str(max(min(pb)-max(pa),min(pa)-max(pb))),'coordinate_scale_denominator':str(den)}
 return {'status':'contact_or_crossing','coplanar':all(dot(na,sub(v,a[0]))==0 for v in b)}
