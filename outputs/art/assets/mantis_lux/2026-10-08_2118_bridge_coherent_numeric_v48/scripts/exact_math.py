"""Exact predicates and deterministic decompositions. No file access or production inputs."""
from fractions import Fraction
from evidence import Halt

class Q(Fraction):
 def __new__(cls,numerator=0,denominator=None):
  q=super().__new__(cls,numerator) if denominator is None else super().__new__(cls,numerator,denominator)
  if max(q.numerator.bit_length(),q.denominator.bit_length())>2048:raise Halt("RESOURCE_STOP","rational_bit_limit",{"numerator_bits":q.numerator.bit_length(),"denominator_bits":q.denominator.bit_length()})
  return q

def checked_operator(name):
 original=getattr(Fraction,name)
 def operation(self,*args):
  value=original(self,*args)
  return Q(value) if isinstance(value,Fraction) else value
 return operation
for _name in ("__add__","__radd__","__sub__","__rsub__","__mul__","__rmul__","__truediv__","__rtruediv__","__neg__","__pos__","__abs__","__pow__"):
 setattr(Q,_name,checked_operator(_name))
from functools import cmp_to_key
from collections import defaultdict
import struct,math

def rational(x):return Q(x)
def vec(x):return tuple(Q(v) for v in x)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def cross3(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def area(r):return sum(cross(a,b) for a,b in edges(r))/2

def ring(r):
 r=[vec(p[:2]) for p in r]
 return r[:-1] if len(r)>1 and r[0]==r[-1] else r

def edges(r):return zip(r,r[1:]+r[:1])
def between(p,a,b):return cross(sub(p,a),sub(b,a))==0 and all(min(x,y)<=z<=max(x,y) for z,x,y in zip(p,a,b))
def intersections(a,b,c,d):
 u,v,w=sub(b,a),sub(d,c),sub(c,a);den=cross(u,v)
 if den:
  t,s=cross(w,v)/den,cross(w,u)/den
  return [add(a,mul(u,t))] if 0<=t<=1 and 0<=s<=1 else []
 if cross(w,u):return []
 return sorted(set(p for p in (a,b,c,d) if between(p,a,b) and between(p,c,d)))
def locate(p,r):
 inside=False
 for a,b in edges(r):
  if between(p,a,b):return 0
  if (a[1]>p[1])!=(b[1]>p[1]):
   xx=a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])
   if xx>p[0]:inside=not inside
 return 1 if inside else -1

def covers(p,rs):return locate(p,rs[0])>=0 and all(locate(p,h)<=0 for h in rs[1:])
def bbox(points):return tuple((min(p[k] for p in points),max(p[k] for p in points)) for k in range(len(points[0])))
def separated(a,b):return next((i for i,(x,y) in enumerate(zip(a,b)) if x[1]<y[0] or y[1]<x[0]),None)
def plane(v):
 a,b,c=v;n=cross3(sub(b,a),sub(c,a))
 if not n[2]:return None
 aa,bb=-n[0]/n[2],-n[1]/n[2]
 return aa,bb,a[2]-aa*a[0]-bb*a[1]
def height(pl,p):return pl[0]*p[0]+pl[1]*p[1]+pl[2]
def shifted(pl,h):return pl[0],pl[1],pl[2]+h

def clip_linear(r,abc):
 """Closed convex halfplane clipping: a*x+b*y+c>=0, preserving zero-dimensional contacts."""
 out=[]
 for u,v in edges(r):
  du,dv=height(abc,u),height(abc,v)
  if du>=0:out.append(u)
  if (du>=0)!=(dv>=0):out.append(add(u,mul(sub(v,u),du/(du-dv))))
 out=[p for i,p in enumerate(out) if i==0 or p!=out[i-1]]
 if len(out)>1 and out[0]==out[-1]:out.pop()
 return out

def clip_triangle(r,t):
 s=1 if area(t)>0 else -1
 for a,b in edges(t):
  u=sub(b,a);r=clip_linear(r,(-s*u[1],s*u[0],s*(u[1]*a[0]-u[0]*a[1]))) if r else []
 return r

def triangles(r,check=lambda *x:None):
 """Deterministic exact ear clipping; collinear diagnostic points removed, original IDs stay in edge ledger."""
 p=list(r)
 while len(p)>3:
  found=False
  for i,b in enumerate(p):
   a,c=p[i-1],p[(i+1)%len(p)]
   if b==a or b==c or (between(b,a,c) and a!=c):p.pop(i);found=True;break
  if not found:break
 if area(p)<0:p.reverse()
 out=[]
 owner=getattr(check,'__self__',None)
 def capacity():
  if owner is not None and hasattr(owner,'ensure'):owner.ensure('proof_triangles',len(out)+1)
 while len(p)>3:
  found=False
  for i,b in enumerate(p):
   a,c=p[i-1],p[(i+1)%len(p)]
   if cross(sub(b,a),sub(c,b))<=0:continue
   if any(q not in (a,b,c) and locate(q,[a,b,c])>=0 for q in p):continue
   capacity();out.append([a,b,c]);p.pop(i);found=True;break
  check(found,'PROOF_INCOMPLETE','ear_clipping_no_valid_ear',{'ring':p})
  if not found:raise ValueError('ear_clipping_no_valid_ear')
 if len(p)==3 and area(p)>0:capacity();out.append(p)
 check(sum(area(t) for t in out)==abs(area(r)),'PROOF_INCOMPLETE','ear_area_cover',{'ring':r})
 return out

def barycentric(p,t):
 den=cross(sub(t[1],t[0]),sub(t[2],t[0]))
 b=cross(sub(p,t[0]),sub(t[2],t[0]))/den;c=cross(sub(t[1],t[0]),sub(p,t[0]))/den
 return 1-b-c,b,c

def b32(x):return struct.unpack('>f',struct.pack('>f',float(x)))[0]
def bithex(x,width):return struct.pack('>f' if width==32 else '>d',float(x)).hex()
def upper_sqrt(x):
 """Exact conservative rational bound rounded upward to multiples of 2^-100."""
 if x==0:return Q(0)
 scale=1<<100;n=(x.numerator*scale*scale+x.denominator-1)//x.denominator
 k=math.isqrt(n)
 if k*k<n:k+=1
 return Q(k,scale)

def pair_tree(left,right,boxes_left,boxes_right,emit,leaf,guard,category,self_pairs=False):
 """A complete recursively partitioned product, with exact AABB separation certificates."""
 def bounds(ids,boxes):return tuple((min(boxes[i][k][0] for i in ids),max(boxes[i][k][1] for i in ids)) for k in range(len(boxes[ids[0]])))
 def rec(aa,bb,path):
  if not aa or not bb:return
  guard('pair_nodes_'+category)
  if self_pairs and max(aa)>=min(bb):
   if len(aa)==len(bb)==1 and aa[0]>=bb[0]:emit({'id':path,'kind':'self_diagonal_or_reversed','left':aa,'right':bb});return
  ab,bbx=bounds(aa,boxes_left),bounds(bb,boxes_right);axis=separated(ab,bbx)
  if axis is not None:
   emit({'id':path,'kind':'excluded','left':aa,'right':bb,'axis':axis,'left_box':ab,'right_box':bbx});return
  if len(aa)==len(bb)==1:
   if self_pairs and aa[0]>=bb[0]:return
   guard('pair_leaves_'+category);w=leaf(aa[0],bb[0]);emit({'id':path,'kind':'tested','left':aa,'right':bb,'evidence':w});return
  if len(aa)>=len(bb):
   m=len(aa)//2;emit({'id':path,'kind':'split_left','left':aa,'right':bb,'children':[path+'0',path+'1']});rec(aa[:m],bb,path+'0');rec(aa[m:],bb,path+'1')
  else:
   m=len(bb)//2;emit({'id':path,'kind':'split_right','left':aa,'right':bb,'children':[path+'0',path+'1']});rec(aa,bb[:m],path+'0');rec(aa,bb[m:],path+'1')
 rec(left,right,'p')

def segment_triangle(a,b,t):
 n=cross3(sub(t[1],t[0]),sub(t[2],t[0]));da,db=dot(n,sub(a,t[0])),dot(n,sub(b,t[0]));axis=max(range(3),key=lambda k:abs(n[k]))
 if n==(0,0,0):return []
 project=lambda p:tuple(p[k] for k in range(3) if k!=axis)
 if da==db==0:
  out=[p for p in (a,b) if locate(project(p),[project(v) for v in t])>=0]
  for u,v in edges(t):
   for pp in intersections(project(a),project(b),project(u),project(v)):
    aa,bb=project(a),project(b)
    if aa==bb:out.append(a)
    else:
     k=next(k for k in range(2) if aa[k]!=bb[k]);q=(pp[k]-aa[k])/(bb[k]-aa[k]);out.append(add(a,mul(sub(b,a),q)))
  return sorted(set(out))
 if da==db or (da>0 and db>0) or (da<0 and db<0):return []
 p=add(a,mul(sub(b,a),da/(da-db)))
 return [p] if locate(project(p),[project(v) for v in t])>=0 else []

def triangle_intersection(a,b):
 out=[]
 for p,q in edges(a):out+=segment_triangle(p,q,b)
 for p,q in edges(b):out+=segment_triangle(p,q,a)
 return sorted(set(out))

def convex_subtract(domain,cover):
 """Disjoint convex pieces of domain minus convex cover, retaining all positive pieces."""
 if area(cover)<0:cover=list(reversed(cover))
 remaining=domain if area(domain)>0 else list(reversed(domain));out=[]
 for a,b in edges(cover):
  u=sub(b,a);line=(-u[1],u[0],u[1]*a[0]-u[0]*a[1]);outside=clip_linear(remaining,tuple(-v for v in line)) if remaining else []
  if len(outside)>=3 and area(outside)>0:out.append(outside)
  remaining=clip_linear(remaining,line) if remaining else []
 return out

def point_segment_distance(p,a,b):
 d=sub(b,a);dd=dot(d,d);t=max(Q(0),min(Q(1),dot(sub(p,a),d)/dd)) if dd else Q(0);q=add(a,mul(d,t));return dot(sub(p,q),sub(p,q)),p,q

def point_triangle_distance(p,t):
 n=cross3(sub(t[1],t[0]),sub(t[2],t[0]));nn=dot(n,n);candidates=[point_segment_distance(p,a,b) for a,b in edges(t)]
 if nn:
  q=sub(p,mul(n,dot(n,sub(p,t[0]))/nn));axis=max(range(3),key=lambda k:abs(n[k]));project=lambda v:tuple(v[k] for k in range(3) if k!=axis)
  if locate(project(q),[project(v) for v in t])>=0:candidates.append((dot(sub(p,q),sub(p,q)),p,q))
 return min(candidates)

def segment_distance(a,b,c,d):
 u,v,w=sub(b,a),sub(d,c),sub(a,c);aa,bb,cc,dd,ee=dot(u,u),dot(u,v),dot(v,v),dot(u,w),dot(v,w);den=aa*cc-bb*bb
 candidates=[point_segment_distance(p,c,d) for p in (a,b)]+[(dist,q,p) for dist,p,q in [point_segment_distance(p,a,b) for p in (c,d)]]
 if den:
  s,t=(bb*ee-cc*dd)/den,(aa*ee-bb*dd)/den
  if 0<=s<=1 and 0<=t<=1:
   p,q=add(a,mul(u,s)),add(c,mul(v,t));candidates.append((dot(sub(p,q),sub(p,q)),p,q))
 return min(candidates)

def triangle_distance(a,b):
 hits=triangle_intersection(a,b)
 if hits:return Q(0),hits[0],hits[0]
 candidates=[point_triangle_distance(p,b) for p in a]+[(d,q,p) for d,p,q in [point_triangle_distance(p,a) for p in b]]+[segment_distance(p,q,r,s) for p,q in edges(a) for r,s in edges(b)]
 return min(candidates)
