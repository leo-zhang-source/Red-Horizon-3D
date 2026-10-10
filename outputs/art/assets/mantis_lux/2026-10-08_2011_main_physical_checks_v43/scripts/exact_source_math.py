"""Exact binary-float rational planar domains; no area/point tolerance or line merging."""
from fractions import Fraction as Q
import itertools
q=lambda x:Q.from_float(float(x))
def point(p):return tuple(q(x) for x in p)
def cross(a,b,p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
def signed(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2 if p else Q(0)
def ccw(p):return p if signed(p)>=0 else list(reversed(p))
def clean(p):
 out=[]
 for v in p:
  if not out or v!=out[-1]:out.append(v)
 if len(out)>1 and out[0]==out[-1]:out.pop()
 return out

def halfclip(poly,a,b,sign=1):
 out=[]
 for p,r in zip(poly,poly[1:]+poly[:1]):
  u,v=sign*cross(a,b,p),sign*cross(a,b,r)
  if u>=0:out.append(p)
  if (u<0)!=(v<0):out.append(tuple(p[k]+(r[k]-p[k])*u/(u-v) for k in range(2)))
 return clean(out)
def clip(poly,domain):
 for a,b in zip(domain,domain[1:]+domain[:1]):
  poly=halfclip(poly,a,b)
  if not poly:break
 return poly

def difference(poly,domain):
 # Convex polygon minus a convex closed domain. Retain every exact positive-area
 # outside piece; zero-area residuals handled separately by exact boundary intervals.
 remain=poly;pieces=[]
 for a,b in zip(domain,domain[1:]+domain[:1]):
  outside=halfclip(remain,a,b,-1)
  if signed(outside)!=0:pieces.append(ccw(outside))
  remain=halfclip(remain,a,b,1)
  if not remain:break
 return pieces

def linear_clip(poly,f,positive=True):
 out=[];sgn=1 if positive else -1
 for p,r in zip(poly,poly[1:]+poly[:1]):
  u,v=sgn*value(f,p),sgn*value(f,r)
  if u>=0:out.append(p)
  if (u<0)!=(v<0):out.append(tuple(p[k]+(r[k]-p[k])*u/(u-v) for k in range(2)))
 return clean(out)

def plane(t):
 a,b,c=t;dx1,dy1=b[0]-a[0],b[1]-a[1];dx2,dy2=c[0]-a[0],c[1]-a[1];det=dx1*dy2-dx2*dy1
 if det==0:return None
 u=((b[2]-a[2])*dy2-(c[2]-a[2])*dy1)/det;v=(dx1*(c[2]-a[2])-dx2*(b[2]-a[2]))/det
 return (u,v,a[2]-u*a[0]-v*a[1])
def value(f,p):return f[0]*p[0]+f[1]*p[1]+f[2]
def bounds(p):return (min(v[0] for v in p),min(v[1] for v in p),max(v[0] for v in p),max(v[1] for v in p))
def overlap(a,b):return a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3] and b[1]<=a[3]
def interval(a,b,poly):
 lo,hi=Q(0),Q(1)
 for p,r in zip(poly,poly[1:]+poly[:1]):
  u,v=cross(p,r,a),cross(p,r,b);delta=v-u
  if delta==0:
   if u<0:return None
  elif delta>0:lo=max(lo,-u/delta)
  else:hi=min(hi,-u/delta)
  if lo>hi:return None
 return (lo,hi)
def covers_unit(intervals):
 end=Q(0);started=False
 for a,b in sorted(intervals):
  if not started and a>0:return False
  if a>end:return False
  end=max(end,b);started=True
 return started and end>=1

def source_records(data):
 out=[]
 for name,d in data.items():
  vertices=[point(v) for v in d['vertices']]
  for i,ids in enumerate(d['triangles']):
   t=[vertices[j] for j in ids];p=ccw([v[:2] for v in t]);out.append({'id':[name,i],'t':t,'poly':p,'plane':plane(t),'box':bounds(p)})
 return out
