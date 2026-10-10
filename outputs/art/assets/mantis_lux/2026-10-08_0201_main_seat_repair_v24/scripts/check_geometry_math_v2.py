"""Independent verifier math on actual evaluated triangles, not construction parameters."""
import math
from mathutils import Vector
area2=lambda p:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
signed2=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
def ccw(p):return p if signed2(p)>=0 else list(reversed(p))
def half(p,a,b,inside=True):
 out=[];side=lambda q:((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0]))*(1 if inside else -1)
 for u,v in zip(p,p[1:]+p[:1]):
  du,dv=side(u),side(v)
  if du>=-1e-8:out.append(u)
  if (du<0)!=(dv<0):out.append([u[i]+(v[i]-u[i])*du/(du-dv) for i in [0,1]])
 return out if len(out)>=3 and area2(out)>1e-9 else []
def clip2(subject,clipping):
 p=subject
 for a,b in zip(clipping,clipping[1:]+clipping[:1]):
  p=half(p,a,b)
  if not p:break
 return p
def subtract2(p,clipping):
 # Convex polygon minus convex clipping polygon, disjoint convex remainder pieces.
 pending=p;result=[]
 for a,b in zip(clipping,clipping[1:]+clipping[:1]):
  if not pending:break
  outside=half(pending,a,b,False)
  if outside:result.append(outside)
  pending=half(pending,a,b,True)
 return result
def plane(v):
 a,b,c=v;n=(b-a).cross(c-a)
 if abs(n.z)<1e-8:return None
 return (-n.x/n.z,-n.y/n.z,(n.dot(a))/n.z)
def evalplane(q,x,y):return q[0]*x+q[1]*y+q[2]
def xy_bounds(p):return (min(q[0] for q in p),max(q[0] for q in p),min(q[1] for q in p),max(q[1] for q in p))
def overlap_bounds(a,b):return not(a[1]<b[0]-1e-6 or b[1]<a[0]-1e-6 or a[3]<b[2]-1e-6 or b[3]<a[2]-1e-6)
def horizontal_contact(a,b,z):
 sets=[]
 for d in [a,b]:
  arr=[]
  for ids in d['f']:
   vs=[d['v'][i] for i in ids]
   if all(abs(v.z-z)<2e-4 for v in vs):
    p=ccw([[v.x,v.y] for v in vs]);arr.append((p,xy_bounds(p)))
  sets.append(arr)
 total=0.;patches=0
 for p,bb in sets[0]:
  for q,bc in sets[1]:
   if overlap_bounds(bb,bc):
    inter=clip2(p,q)
    if inter:total+=area2(inter);patches+=1
 return {'z':z,'actual_area_m2':total,'intersection_polygons':patches,'flat_triangles':[len(x) for x in sets]}
def inside_tri(p,vs,tol=1e-5):
 a,b,c=vs;u=b-a;v=c-a;w=p-a;den=u.dot(u)*v.dot(v)-u.dot(v)**2
 if abs(den)<1e-15:return False
 s=(w.dot(u)*v.dot(v)-w.dot(v)*u.dot(v))/den;t=(w.dot(v)*u.dot(u)-w.dot(u)*u.dot(v))/den
 return s>=-tol and t>=-tol and s+t<=1+tol
def intersection_points(a,b):
 na=(a[1]-a[0]).cross(a[2]-a[0]);nb=(b[1]-b[0]).cross(b[2]-b[0]);na.normalize();nb.normalize();points=[]
 if abs(abs(na.dot(nb))-1)<1e-7 and abs(na.dot(b[0]-a[0]))<2e-4:
  axis=max(range(3),key=lambda i:abs(na[i]));dims=[i for i in range(3) if i!=axis];pa=ccw([[v[i] for i in dims] for v in a]);pb=ccw([[v[i] for i in dims] for v in b]);poly=clip2(pa,pb)
  for q in poly:
   v=Vector((0,0,0));v[dims[0]],v[dims[1]]=q;v[axis]=(na.dot(a[0])-sum(na[i]*v[i] for i in dims))/na[axis];points.append(v)
 for tri,target,n in [(a,b,nb),(b,a,na)]:
  for u,v in zip(tri,tri[1:]+tri[:1]):
   du=n.dot(u-target[0]);dv=n.dot(v-target[0])
   if abs(du)<2e-4 and inside_tri(u,target):points.append(u)
   if du*dv<0:
    p=u+(v-u)*(du/(du-dv))
    if inside_tri(p,target):points.append(p)
 return points

def aabb_triangle_candidates(d,cell_size=5.0):
 # Independent spatial hash of actual triangle AABBs. Never calls BVH self-overlap.
 buckets={};boxes=[];pairs=set()
 for i,f in enumerate(d['f']):
  v=[d['v'][j] for j in f];lo=[min(p[k] for p in v) for k in range(3)];hi=[max(p[k] for p in v) for k in range(3)];boxes.append((lo,hi))
  for x in range(math.floor(lo[0]/cell_size),math.floor(hi[0]/cell_size)+1):
   for y in range(math.floor(lo[1]/cell_size),math.floor(hi[1]/cell_size)+1):
    for z in range(math.floor(lo[2]/cell_size),math.floor(hi[2]/cell_size)+1):
     key=(x,y,z)
     for j in buckets.get(key,[]):
      lj,hj=boxes[j]
      if all(lo[k]<=hj[k]+1e-7 and lj[k]<=hi[k]+1e-7 for k in range(3)):pairs.add((j,i))
     buckets.setdefault(key,[]).append(i)
 return sorted(pairs)
def boundary_only_contact(d,ia,ib,points,tolerance=2e-4):
 common=set(d['f'][ia])&set(d['f'][ib])
 if len(common)==3:return False
 shared=[d['v'][i] for i in common]
 def legal(p):
  if any((p-v).length<=tolerance for v in shared):return True
  if len(shared)==2:
   a,b=shared;edge=b-a;t=(p-a).dot(edge)/edge.length_squared
   return -1e-7<=t<=1+1e-7 and (p-(a+edge*t)).length<=tolerance
  return False
 return bool(points) and all(legal(p) for p in points)
def mesh_orientation_volume(d):
 directions={};seen=set();duplicates=[];degenerate=[];volume=0.;origin=sum(d['v'],Vector())/len(d['v'])
 for i,tri in enumerate(d['f']):
  xyz=[d['v'][j] for j in tri];key=tuple(sorted(tuple(round(c,6) for c in v) for v in xyz))
  if key in seen:duplicates.append(i)
  seen.add(key)
  if (xyz[1]-xyz[0]).cross(xyz[2]-xyz[0]).length/2<1e-7:degenerate.append(i)
  a,b,c=[p-origin for p in xyz];volume +=a.dot(b.cross(c))/6
  for a,b in zip(tri,tri[1:]+tri[:1]):directions.setdefault(tuple(sorted((a,b))),[]).append(1 if a<b else -1)
 bad=[{'edge':list(k),'directions':v} for k,v in directions.items() if len(v)!=2 or sum(v)!=0]
 return {'signed_volume_m3':volume,'orientation_or_edge_incidence_failures':len(bad),'edge_examples':bad[:20],'duplicate_triangles':duplicates,'degenerate_triangles':degenerate}
