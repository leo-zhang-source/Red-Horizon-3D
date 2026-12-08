"""Bounded local projected upper-envelope partition; data-only geometry helpers."""
import math,time
from fractions import Fraction as F
EPS_AREA=0

def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2

def half(poly,fn,positive=True):
 if not poly:return []
 out=[];a=poly[-1];fa=fn(a)*(1 if positive else -1)
 for b in poly:
  fb=fn(b)*(1 if positive else -1)
  if (fa>=0)!=(fb>=0):
   t=fa/(fa-fb);out.append(tuple(a[i]+t*(b[i]-a[i]) for i in range(len(a))))
  if fb>=0:out.append(b)
  a,fa=b,fb
 return out

def clip(poly,tri):
 tri=list(tri)
 if area(tri)<0:tri.reverse()
 for a,b in zip(tri,tri[1:]+tri[:1]):
  poly=half(poly,lambda q,a=a,b=b:cross(a,b,q))
  if len(poly)<3:return []
 return poly

def subtract(poly,cutter):
 if len(cutter)<3 or abs(area(cutter))<EPS_AREA:return [poly]
 if area(cutter)<0:cutter=cutter[::-1]
 remaining=poly;out=[]
 for a,b in zip(cutter,cutter[1:]+cutter[:1]):
  fn=lambda q,a=a,b=b:cross(a,b,q)
  outside=half(remaining,fn,False)
  if len(outside)>2 and abs(area(outside))>EPS_AREA:out.append(outside)
  remaining=half(remaining,fn,True)
  if len(remaining)<3 or abs(area(remaining))<=EPS_AREA:break
 return out

def plane(v,q):
 den=cross(*v)
 return (cross(v[1],v[2],q)*v[0][2]+cross(v[2],v[0],q)*v[1][2]+cross(v[0],v[1],q)*v[2][2])/den

def coeff(v):
 a,b,c=v;den=cross(a,b,c);ax=((b[2]-a[2])*(c[1]-a[1])-(c[2]-a[2])*(b[1]-a[1]))/den;by=((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]))/den;return (ax,by,a[2]-ax*a[0]-by*a[1])

def bbox(p):return (min(v[0] for v in p),max(v[0] for v in p),min(v[1] for v in p),max(v[1] for v in p))
def overlaps(a,b):return not(a[1]<b[0] or b[1]<a[0] or a[3]<b[2] or b[3]<a[2])

def profile_rows(raw,us):
 rows={}
 for v in raw:rows.setdefault(round(v[1],5),[]).append(v)
 rows=[sorted(r,key=lambda q:q[0]) for _,r in sorted(rows.items(),reverse=True)]
 assert len(rows)==17 and all(len(r)==5 for r in rows)
 out=[]
 for j,row in enumerate(rows):
  r=[];orig=[-1,-.4,0,.4,1]
  for u in us:
   k=next((i for i in range(4) if orig[i]<=u<=orig[i+1]),3);t=(u-orig[k])/(orig[k+1]-orig[k]);x=row[k][0]*(1-t)+row[k+1][0]*t;z=row[k][2]*(1-t)+row[k+1][2]*t;a=min(1,max(0,(1-abs(u))/.6));w=a*a*(3-2*a) if j not in (0,16) else 0;r.append((x,row[0][1],z,w))
  out.append(r)
 return out

def partition(records,profiles,deadline):
 profiles=[[tuple(F(x) for x in q) for q in row] for row in profiles];footbox=bbox([v for row in profiles for v in row]);source=[]
 for name,g in records.items():
  for ti,t in enumerate(g['triangles']):
   v=[tuple(F(x) for x in g['vertices'][i]) for i in t]
   if cross(*v)==0 or not overlaps(footbox,bbox(v)):continue
   source.append({'object':name,'triangle':ti,'vertices':v,'box':bbox(v),'order':len(source),'plane':coeff(v)})
 result=[];area_before=0;max_pieces=0
 for j in range(len(profiles)-1):
  for k in range(len(profiles[0])-1):
   a,b,c,d=profiles[j][k],profiles[j][k+1],profiles[j+1][k+1],profiles[j+1][k]
   for profile in [(a,b,c),(a,c,d)]:
    area_before+=abs(area(list(profile)));pb=bbox(profile)
    for owner in source:
     if 'upper' not in owner['object'] or not overlaps(pb,owner['box']):continue
     poly=clip(list(profile),owner['vertices'])
     if len(poly)<3 or abs(area(poly))<=EPS_AREA:continue
     fragments=[poly]
     for other in source:
      if other is owner or not overlaps(owner['box'],other['box']) or not overlaps(pb,other['box']):continue
      dc=tuple(a-b for a,b in zip(other['plane'],owner['plane']))
      fn=lambda q,dc=dc:dc[0]*q[0]+dc[1]*q[1]+dc[2]
      if all(x==0 for x in dc):
       if other['order']>owner['order']:continue
       shadow=other['vertices']
      else:
       shadow=half(list(other['vertices']),fn)
       if len(shadow)<3 or abs(area(shadow))<=EPS_AREA:continue
      fragments=[q for f in fragments for q in subtract(f,shadow)]
      assert len(fragments)<=256,'Local partition capacity exceeded'
      if not fragments:break
     max_pieces=max(max_pieces,len(fragments))
     for f in fragments:
      if area(f)<0:f.reverse()
      result.append({'polygon':f,'owner':owner,'profile_cell':[j,k]})
     assert time.monotonic()<deadline,'Local partition deadline'
     assert len(result)<12000,'Local cell budget exceeded'
 total=sum(abs(area(x['polygon'])) for x in result)
 assert total==area_before,'Upper envelope area coverage differs: '+str({'profile_area':float(area_before),'envelope_area':float(total),'cells':len(result),'max_fragments':max_pieces})
 return result,{'local_triangles':len(source),'cells':len(result),'profile_area':float(area_before),'envelope_area':float(total),'max_fragments':max_pieces}
