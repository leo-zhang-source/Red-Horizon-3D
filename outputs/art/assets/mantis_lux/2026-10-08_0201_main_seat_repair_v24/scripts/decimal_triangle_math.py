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

