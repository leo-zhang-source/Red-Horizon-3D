"""One deterministic exact convex arrangement. Diagnostic cuts stay separate from physical faces."""
from exact_math import *

def cut(poly,line):
 a=clip_linear(poly,line);b=clip_linear(poly,tuple(-x for x in line));return [x for x in (a,b) if len(x)>=3 and area(x)>0]

def split_domains(domain,boundaries,E):
 cells=triangles(domain,E.check)
 E.reserve('proof_triangles',len(cells))
 for ci,(cid,a,b) in enumerate(boundaries):
  E.tick()
  if a==b:continue
  d=sub(b,a);line=(-d[1],d[0],d[1]*a[0]-d[0]*a[1]);new=[];sb=bbox([a,b])
  for poly in cells:
   if separated(bbox(poly),sb) is not None:new.append(poly);continue
   values=[height(line,p) for p in poly]
   if min(values)<0<max(values):
    # Segment touches the cell or lies in it: extend its support line only as a diagnostic subdivision.
    touches=locate(a,poly)>=0 or locate(b,poly)>=0 or any(intersections(a,b,u,v) for u,v in edges(poly))
    if touches:
     E.reserve('events');pieces=cut(poly,line);E.reserve('proof_triangles',len(pieces)-1);new.extend(pieces)
     E.emit('arrangement_steps',{'constraint_id':cid,'old':poly,'new':pieces,'line':line});continue
   new.append(poly)
  cells=new
  if ci%100==0:E.progress('arrangement_boundary_'+str(ci))
 return cells

def highest_split(poly,raws,E):
 """Partition convex cell at every relevant pairwise source height crossing, deterministic order."""
 out=[poly]
 for i,a in enumerate(raws):
  for b in raws[i+1:]:
   E.reserve('pair_leaves_highest');diff=tuple(x-y for x,y in zip(a['plane'],b['plane']))
   if diff==(0,0,0):continue
   new=[]
   for p in out:
    v=[height(diff,u) for u in p]
    if min(v)<0<max(v):
     E.reserve('events');cc=cut(p,diff);E.reserve('proof_triangles',len(cc)-1);new.extend(cc);E.emit('highest_splits',{'left':a['id'],'right':b['id'],'old':p,'new':cc,'difference':diff})
    else:new.append(p)
   out=new
 return out

def centroid(poly):return mul(tuple(sum(v[k] for v in poly) for k in range(2)),Q(1,len(poly)))

def merge_rings(polygons,E):
 """Exact boundary cancellation with all existing vertices inserted on collinear edge intervals."""
 points=sorted({p for r in polygons for p in r});segments={}
 for r in polygons:
  for a,b in edges(r):
   nodes=sorted((p for p in points if between(p,a,b)),key=lambda p:dot(sub(p,a),sub(b,a)))
   for u,v in zip(nodes,nodes[1:]):
    if (v,u) in segments:del segments[(v,u)]
    else:
     E.check((u,v) not in segments,'PROOF_INCOMPLETE','overlapping_union_boundary',{'edge':[u,v]});segments[(u,v)]=1
 by_start={}
 for a,b in segments:by_start.setdefault(a,[]).append(b)
 E.check(all(len(v)==1 for v in by_start.values()),'PROOF_INCOMPLETE','physical_union_nonmanifold_boundary',{'bad':[(k,v) for k,v in by_start.items() if len(v)!=1]})
 loops=[]
 while segments:
  start=min(segments)[0];r=[];a=start
  while True:
   r.append(a);b=by_start[a][0];E.check((a,b) in segments,'PROOF_INCOMPLETE','union_cycle_broken',{'edge':[a,b]});del segments[(a,b)];a=b
   if a==start:break
  loops.append(r)
 return loops

def triangulate_region(loops,E,protected_points=frozenset()):
 """Hole bridges are proof/triangulation seams, not erased physical interfaces."""
 outers=[r for r in loops if area(r)>0];holes=[r for r in loops if area(r)<0];out=[]
 for outer in sorted(outers,key=lambda r:min(r)):
  assigned=[h for h in holes if locate(h[0],outer)>0];poly=list(outer)
  for h in sorted(assigned,key=lambda r:min(r)):
   candidates=[]
   for i,a in enumerate(poly):
    for j,b in enumerate(h):
     hits=[q for loop in [poly]+assigned for c,d in edges(loop) for q in intersections(a,b,c,d) if q not in (a,b)]
     mid=mul(add(a,b),Q(1,2))
     if not hits and locate(mid,outer)>=0 and all(locate(mid,k)<=0 for k in assigned):candidates.append((dot(sub(a,b),sub(a,b)),a,b,i,j))
   E.check(bool(candidates),'PROOF_INCOMPLETE','no_exact_hole_bridge',{'outer':outer,'hole':h})
   _,a,b,i,j=min(candidates);cycle=h[j:]+h[:j];poly=poly[:i+1]+cycle+[b,a]+poly[i+1:]
  # Ear decomposition of weakly simple bridged polygon retains exact area. Any unresolved degeneracy stops honestly.
  ts=triangles(poly,E.check);out.extend(ts)
 E.check(sum(area(t) for t in out)==sum(area(r) for r in loops),'PROOF_INCOMPLETE','region_triangle_coverage',{'loops':loops})
 # Reinsert each protected corner on triangle edges by deterministic exact splitting, without requiring diagnostic nodes.
 for p in sorted(protected_points):
  new=[]
  for t in out:
   done=False
   for i,(a,b) in enumerate(edges(t)):
    if p not in (a,b) and between(p,a,b):new.extend([[a,p,t[(i+2)%3]],[p,b,t[(i+2)%3]]]);done=True;break
   if not done:new.append(t)
  out=new
 return out
