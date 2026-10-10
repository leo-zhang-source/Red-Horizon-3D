"""Pure literal-capable exact primitives. No files, project geometry, or production entry imports."""
from fractions import Fraction as Q
from collections import Counter
class Stop(Exception):
 def __init__(self,kind,detail):super().__init__(kind);self.kind=kind;self.detail=detail
class Budget:
 def __init__(self,limits,clock=lambda:0,deadline=1e100):self.limits=limits;self.clock=clock;self.deadline=deadline;self.counts={}
 def tick(self,key='ops',n=1):
  z=self.counts.get(key,0)+n
  if z>self.limits.get(key,10**9):raise Stop('RESOURCE_STOP',{'counter':key,'attempted':z,'committed':self.counts.get(key,0),'cap':self.limits.get(key,10**9)})
  self.counts[key]=z
  if self.clock()>self.deadline:raise Stop('RESOURCE_STOP',{'clock':'worker deadline','counts':self.counts.copy()})
 def number(self,x):
  x=Q(x)
  if max(x.numerator.bit_length(),x.denominator.bit_length())>self.limits.get('fraction_bits',16384):raise Stop('RESOURCE_STOP',{'fraction_bits':max(x.numerator.bit_length(),x.denominator.bit_length())})
  return x
B=Budget({})
def set_budget(b):global B;B=b
def push(seq,value,key):
 if len(seq)>=B.limits[key]:raise Stop('RESOURCE_STOP',{'array':key,'attempted':len(seq)+1,'cap':B.limits[key]})
 seq.append(value)
q=lambda x:B.number(Q.from_float(x) if isinstance(x,float) else Q(x))
def clean(p):
 out=[]
 for v in p:
  v=tuple(q(x) for x in v)
  if not out or v!=out[-1]:out.append(v)
 if len(out)>1 and out[0]==out[-1]:out.pop()
 if len(out)>B.limits.get('polygon_vertices',128):raise Stop('RESOURCE_STOP',{'polygon_vertices':len(out)})
 return out
cross=lambda a,b,c:q((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
def area(p):return q(Q(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2) if p else Q(0)
def ccw(p):p=clean(p);return p if area(p)>=0 else list(reversed(p))
def lin(f,p):return q(f[0]*p[0]+f[1]*p[1]+f[2])
def clip_line(p,f,sgn=1):
 B.tick('clips');out=[]
 for a,b in zip(p,p[1:]+p[:1]):
  u,v=sgn*lin(f,a),sgn*lin(f,b)
  if u>=0:push(out,a,'polygon_vertices')
  if (u<0)!=(v<0):
   t=q(u/(u-v));push(out,tuple(q(a[k]+t*(b[k]-a[k])) for k in range(len(a))),'polygon_vertices')
 return clean(out)
def edge_line(a,b):return (a[1]-b[1],b[0]-a[0],q(b[1]*a[0]-b[0]*a[1]))
def clip(p,domain):
 for a,b in zip(domain,domain[1:]+domain[:1]):
  p=clip_line(p,edge_line(a,b))
  if not p:break
 return p

def difference(p,domain):
 out=[]
 for a,b in zip(domain,domain[1:]+domain[:1]):
  f=edge_line(a,b);outside=clip_line(p,f,-1)
  if area(outside)>0:out.append(outside);B.tick('fragments')
  p=clip_line(p,f)
  if not p:break
 return out

def box(p):return(min(v[0] for v in p),min(v[1] for v in p),max(v[0] for v in p),max(v[1] for v in p))
def overlap(a,b):return a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3] and b[1]<=a[3]
def plane(t):
 a,b,c=t;det=cross(a,b,c)
 if not det:return None
 u=q(((b[2]-a[2])*(c[1]-a[1])-(c[2]-a[2])*(b[1]-a[1]))/det)
 v=q(((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]))/det)
 return(u,v,q(a[2]-u*a[0]-v*a[1]))
def segment_interval(a,b,domain):
 lo,hi=Q(0),Q(1)
 for p,r in zip(domain,domain[1:]+domain[:1]):
  u,v=cross(p,r,a),cross(p,r,b);d=v-u
  if not d:
   if u<0:return None
  elif d>0:lo=max(lo,q(-u/d))
  else:hi=min(hi,q(-u/d))
  if lo>hi:return None
 return lo,hi

def trim(p):
 p=list(p)
 while len(p)>1 and p[-1]==0:p.pop()
 return p or [Q(0)]
def padd(a,b):
 B.tick('poly_ops');n=max(len(a),len(b))
 if n>B.limits.get('poly_coefficients',200):raise Stop('RESOURCE_STOP',{'poly_coefficients':n})
 out=[Q(0)]*n
 for i in range(len(out)):out[i]=q((a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0))
 return trim(out)
def pscale(a,c):return trim([q(x*c) for x in a])
def pmul(a,b):
 B.tick('poly_ops');n=len(a)+len(b)-1
 if n>B.limits.get('poly_coefficients',200):raise Stop('RESOURCE_STOP',{'poly_coefficients':n})
 out=[Q(0)]*n
 for i,x in enumerate(a):
  for j,y in enumerate(b):out[i+j]=q(out[i+j]+x*y)
 return trim(out)
def peval(p,x):
 B.tick('poly_evaluations');v=Q(0)
 for c in reversed(p):v=q(v*x+c)
 return v

def pdiv(a,b):
 a=trim(a);b=trim(b)
 if b==[0]:raise Stop('EXECUTION_FAULT',{'division':'zero polynomial'})
 quotient=[Q(0)]*max(1,len(a)-len(b)+1)
 while a!=[0] and len(a)>=len(b):
  B.tick('poly_divisions');k=len(a)-len(b);v=q(a[-1]/b[-1]);quotient[k]=v
  a=padd(a,[Q(0)]*k+pscale(b,-v))
 return trim(quotient),a

def monic(p):p=trim(p);return pscale(p,Q(1)/p[-1]) if p!=[0] else p

def pgcd(a,b):
 while b!=[0]:a,b=b,pdiv(a,b)[1]
 return monic(a)
def derivative(p):return trim([q(i*p[i]) for i in range(1,len(p))])
def exactdiv(a,b):v,r=pdiv(a,b);assert r==[0];return v

def odd_factor(p):
 p=monic(p);c=pgcd(p,derivative(p));w=exactdiv(p,c);odd=[Q(1)];i=1
 while len(w)>1:
  y=pgcd(w,c);z=exactdiv(w,y)
  if i%2:odd=pmul(odd,z)
  w=y;c=exactdiv(c,y);i+=1
  if i>5:raise Stop('EXECUTION_FAULT',{'squarefree_degree':len(p)-1})
 return monic(odd)
def variations(seq,x):
 signs=[1 if v>0 else -1 for v in (peval(p,x) for p in seq) if v!=0]
 return sum(a!=b for a,b in zip(signs,signs[1:]))
def nonnegative(p):
 """Exact sign classification on closed [0,1], degree<=3. Rational negative witness or finite unknown."""
 p=trim(p);B.tick('sign_proofs')
 if len(p)>4:raise Stop('EXECUTION_FAULT',{'sign_degree':len(p)-1})
 if p==[0]:return {'kind':'identically_zero'}
 for t in [Q(0),Q(1)]:
  z=peval(p,t)
  if z<0:raise Stop('COUNTEREXAMPLE',{'t':t,'value':z,'polynomial':p})
 odd=odd_factor(p)
 for t in [Q(0),Q(1)]:
  if len(odd)>1 and peval(odd,t)==0:odd=exactdiv(odd,[-t,Q(1)])
 seq=[odd]
 if len(odd)>1:
  seq.append(derivative(odd))
  while True:
   r=pscale(pdiv(seq[-2],seq[-1])[1],-1)
   if r==[0]:break
   seq.append(r)
 count=variations(seq,Q(0))-variations(seq,Q(1)) if len(odd)>1 else 0
 probe=None
 for denominator in range(2,8):
  t=Q(1,denominator);value=peval(p,t)
  if value:probe=(t,value);break
 if probe is None:raise Stop('EXECUTION_FAULT',{'sign_probe':'nonzero cubic vanished at six distinct points'})
 if probe[1]<0:raise Stop('COUNTEREXAMPLE',{'t':probe[0],'value':probe[1],'polynomial':p})
 if not count:
  return {'kind':'no_interior_odd_roots_positive_sign','odd_factor_without_boundary_roots':odd,'sturm':seq,'variations':[variations(seq,Q(0)),variations(seq,Q(1))],'probe':probe}
 # Any odd interior root implies a negative interval. Find only a witness; inability to localize is unknown, never pass.
 queue=[(Q(0),Q(1),0)];visits=0
 while queue:
  lo,hi,depth=queue.pop();visits+=1;B.tick('witness_nodes')
  if visits>B.limits.get('witness_nodes_per_proof',512) or depth>B.limits.get('witness_depth',64):break
  mid=(lo+hi)/2;value=peval(p,mid)
  if value<0:raise Stop('COUNTEREXAMPLE',{'t':mid,'value':value,'polynomial':p,'odd_roots':count})
  for a,b in [(lo,mid),(mid,hi)]:
   if variations(seq,a)-variations(seq,b)>0:queue.append((a,b,depth+1))
 raise Stop('UNPROVED',{'kind':'odd-root negative interval witness not localized within fixed bounds','polynomial':p,'odd_roots':count})

def b_edge(y0,y1):
 mid=(y0+y1)/2
 if mid<=-781:return [Q(153,2)]
 if mid>=-773:return [Q(161,2)]
 u=[q((y0+781)/8),q((y1-y0)/8)];u2=pmul(u,u);u3=pmul(u2,u)
 return padd([Q(153,2)],pscale(padd(pscale(u2,3),pscale(u3,-2)),4))
def b_value(y):
 if y<=-781:return Q(153,2)
 if y>=-773:return Q(161,2)
 t=(y+781)/8;return q(Q(153,2)+4*(3*t*t-2*t*t*t))
def split_bands(poly):
 out=[]
 for lo,hi in [(None,Q(-781)),(Q(-781),Q(-773)),(Q(-773),None)]:
  p=poly
  if lo is not None:p=clip_line(p,(0,1,-lo))
  if hi is not None:p=clip_line(p,(0,-1,hi))
  if p:out.append(p)
 return out

def check_polygon(poly,pl,kind,emit,identity):
 """For g=b(y)-affine(x,y) or opposite, extrema occur on polygon boundary: x-linear fibres."""
 for part in split_bands(poly):
  pairs=list(zip(part,part[1:]+part[:1])) if len(part)>1 else [(part[0],part[0])]
  for a,b in pairs:
   z0,z1=lin(pl,a),lin(pl,b);z=[z0,z1-z0]
   if kind=='S_cap':g=padd([Q(165,2)],pscale(z,-1))
   elif kind=='upper_half':g=padd(padd(b_edge(a[1],b[1]),pscale(z,-1)),[-Q(1,2)])
   elif kind=='shell_below':g=padd(b_edge(a[1],b[1]),pscale(z,-1))
   elif kind=='lower_thickness':g=padd(padd(z,pscale(b_edge(a[1],b[1]),-1)),[Q('22.150')])
   else:raise Stop('EXECUTION_FAULT',{'unknown_inequality':kind})
   try:certificate=nonnegative(g)
   except Stop as e:
    e.detail.update({'identity':identity,'condition':kind,'edge':[a,b],'owner_plane':pl,'qualifying_polygon':part})
    if 't' in e.detail:e.detail['xy']=tuple(q(a[k]+e.detail['t']*(b[k]-a[k])) for k in range(2))
    raise
   emit({'type':'edge_sign','identity':identity,'condition':kind,'edge':[a,b],'polynomial':g,'certificate':certificate})
