"""Exact 2D constraint graph, not a mesh. No planes chosen by nearest or center-only tests."""
from fractions import Fraction as F
from functools import cmp_to_key
from collections import defaultdict
from shapely.geometry import LineString,Point,box
from shapely.strtree import STRtree
import numpy as np

def Q(v):return (F(float(v[0])),F(float(v[1])))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def mul(a,t):return (a[0]*t,a[1]*t)
def point(a):return [float(a[0]),float(a[1])]
def rat(a):return [str(a[0]),str(a[1])]
def between(p,a,b):return cross(sub(p,a),sub(b,a))==0 and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])
def intersections(a,b,c,d):
 u=sub(b,a);v=sub(d,c);w=sub(c,a);den=cross(u,v)
 if den:
  t=cross(w,v)/den;s=cross(w,u)/den
  return [add(a,mul(u,t))] if 0<=t<=1 and 0<=s<=1 else []
 if cross(w,u):return []
 return sorted(set(p for p in [a,b,c,d] if between(p,a,b) and between(p,c,d)))
def area(ring):return sum(cross(a,b) for a,b in zip(ring,ring[1:]+ring[:1]))/2

def location_ring(p,ring):
 inside=False;x,y=p
 for a,b in zip(ring,ring[1:]+ring[:1]):
  if between(p,a,b):return 0
  if (a[1]>y)!=(b[1]>y):
   xx=a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
   if xx>x:inside=not inside
 return 1 if inside else -1

def covers(p,rings):
 o=location_ring(p,rings[0])
 if o<0:return False
 for h in rings[1:]:
  q=location_ring(p,h)
  if q==1:return False
 return True

def graph_from_constraints(constraints,limits,check,progress):
 # Identical rational endpoints/overlaps merge by exact identity only, never XY proximity.
 segs={};points=[]
 for c in constraints:
  for ring_index,ring in enumerate(c['rings']):
   for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
    if a==b:
     points.append({'constraint':c['id'],'ring':ring_index,'edge':j,'point':rat(a),'kind':'zero_length_original_constraint'});continue
    key=tuple(sorted((a,b)));segs.setdefault(key,[]).append({'constraint':c['id'],'ring':ring_index,'edge':j,'oriented_endpoints':[rat(a),rat(b)]})
 check(len(segs)<=limits['max_segments'],'segment_resource_cap',{'count':len(segs)})
 keys=list(segs);geoms=[LineString([point(a),point(b)]) for a,b in keys];tree=STRtree(geoms);splits=[set(k) for k in keys];events=[];pairs=0
 for i,(a,b) in enumerate(keys):
  lo=[min(float(a[j]),float(b[j])) for j in [0,1]];hi=[max(float(a[j]),float(b[j])) for j in [0,1]]
  for j in tree.query(box(np.nextafter(lo[0],-np.inf),np.nextafter(lo[1],-np.inf),np.nextafter(hi[0],np.inf),np.nextafter(hi[1],np.inf))):
   j=int(j)
   if j<=i:continue
   pairs+=1;check(pairs<=limits['max_intersection_pairs'],'pair_resource_cap',{'count':pairs});pp=intersections(a,b,*keys[j])
   if pp:
    check(len(events)<limits['max_intersection_events'],'intersection_event_resource_cap',{'count':len(events)})
    check(all(max(v.numerator.bit_length(),v.denominator.bit_length())<=limits['max_rational_bits'] for p in pp for v in p),'rational_complexity_resource_cap',{'segments':[i,j]})
    splits[i].update(pp);splits[j].update(pp);events.append({'segments':[i,j],'kind':'point' if len(pp)==1 else 'collinear_overlap','points':[rat(p) for p in pp]})
  if i%200==0:progress('exact_intersections',{'segments_processed':i,'candidate_pairs':pairs})
 edge_sources={}
 for i,(a,b) in enumerate(keys):
  dx,dy=sub(b,a);ss=sorted(splits[i],key=lambda p:(p[0]-a[0])*dx+(p[1]-a[1])*dy)
  for u,v in zip(ss,ss[1:]):
   if u==v:continue
   edge_sources.setdefault(tuple(sorted((u,v))),[]).append({'original_segment':i,'original_constraints':segs[(a,b)]})
   check(len(edge_sources)<=limits['max_edges'],'edge_resource_cap',{'count':len(edge_sources)})
 check(len(edge_sources)<=limits['max_edges'],'edge_resource_cap',{'count':len(edge_sources)})
 vertices=sorted({p for e in edge_sources for p in e});vid={p:i for i,p in enumerate(vertices)};edges=[(vid[a],vid[b]) for a,b in edge_sources];adj=defaultdict(list)
 check(len(vertices)<=limits['max_nodes'],'node_resource_cap',{'count':len(vertices)})
 for a,b in edges:adj[a].append(b);adj[b].append(a)
 def angle_cmp(origin,a,b):
  u=sub(vertices[a],vertices[origin]);v=sub(vertices[b],vertices[origin]);hu=0 if u[1]>0 or (u[1]==0 and u[0]>=0) else 1;hv=0 if v[1]>0 or (v[1]==0 and v[0]>=0) else 1
  if hu!=hv:return -1 if hu<hv else 1
  z=cross(u,v);return -1 if z>0 else (1 if z<0 else 0)
 for v in adj:adj[v].sort(key=cmp_to_key(lambda a,b:angle_cmp(v,a,b)))
 seen=set();cycles=[]
 for a,b in (directed for u,v in edges for directed in [(u,v),(v,u)]):
  if (a,b) in seen:continue
  start=(a,b);ring=[];local=set()
  while (a,b) not in local:
   check((a,b) not in seen,'halfedge_conflict',{'edge':[a,b]});local.add((a,b));seen.add((a,b));ring.append(a);vv=adj[b];j=vv.index(a);a,b=b,vv[(j-1)%len(vv)]
  check((a,b)==start,'cycle_does_not_close',{'start':start,'ended':[a,b]});aa=area([vertices[i] for i in ring]);check(aa!=0,'zero_area_cycle',{'vertices':ring});cycles.append({'id':'cycle.%06d'%len(cycles),'vertices':ring,'area':aa})
  check(len(cycles)<=limits['max_cycles'],'cycle_resource_cap',{'count':len(cycles)})
 # Exact left-side witness, used for topology labelling only; full source closure is checked later.
 def witness(cycle):
  a,b=[vertices[i] for i in cycle['vertices'][:2]];mid=mul(add(a,b),F(1,2));u=sub(b,a);n=(-u[1],u[0]);step=F(1,2**256);end=add(mid,mul(n,step));near=tree.query(Point(point(mid)).buffer(1e-6))
  for j in near:
   for q in intersections(mid,end,*keys[int(j)]):
    if q==mid:continue
    t=(q[0]-mid[0])/n[0] if n[0] else (q[1]-mid[1])/n[1]
    if 0<t<=step:step=t/2;end=add(mid,mul(n,step))
  return end
 for c in cycles:c['witness']=witness(c)
 positive=[c for c in cycles if c['area']>0];negative=[c for c in cycles if c['area']<0];holes=defaultdict(list);unbounded=[]
 pgeoms=[]
 for c in positive:
  rr=[vertices[i] for i in c['vertices']];xs=[float(p[0]) for p in rr];ys=[float(p[1]) for p in rr];pgeoms.append(box(min(xs)-1e-8,min(ys)-1e-8,max(xs)+1e-8,max(ys)+1e-8))
 ptree=STRtree(pgeoms)
 for c in negative:
  candidates=[positive[int(i)] for i in ptree.query(Point(point(c['witness']))) if location_ring(c['witness'],[vertices[j] for j in positive[int(i)]['vertices']])==1]
  if candidates:holes[min(candidates,key=lambda q:q['area'])['id']].append(c)
  else:unbounded.append(c['id'])
 cells=[]
 for c in positive:
  rings=[c['vertices']]+[h['vertices'] for h in holes[c['id']]];aa=c['area']+sum(h['area'] for h in holes[c['id']]);check(aa>0,'nonpositive_cell',{'cycle':c['id']});cells.append({'id':'cell.%06d'%len(cells),'cycle':c['id'],'rings':rings,'witness':c['witness'],'area':aa})
 return {'vertices':vertices,'edges':edges,'edge_sources':list(edge_sources.values()),'original_segments':[{'endpoints':[rat(a),rat(b)],'origins':segs[(a,b)]} for a,b in keys],'cycles':cycles,'cells':cells,'intersection_events':events,'original_point_constraints':points,'unbounded_cycles':unbounded,'stats':{'original_segments':len(keys),'intersection_candidates':pairs,'nodes':len(vertices),'edges':len(edges),'cycles':len(cycles),'cells':len(cells)}}
