"""Pure source-domain proof routines; callers supply data. Never reads files."""
import math_core as M
from fractions import Fraction as Q
from collections import Counter

def records(objects):
 out=[]
 for name,d in sorted(objects.items()):
  vs=[]
  for v in d['vertices']:
   M.B.tick('input_vertices');vs.append(tuple(M.q(x) for x in v))
  for i,ids in enumerate(d['triangles']):
   M.B.tick('input_triangles')
   if len(ids)!=3 or any(not isinstance(j,int) or isinstance(j,bool) or j<0 or j>=len(vs) for j in ids):raise M.Stop('UNPROVED',{'source':name,'triangle':i,'invalid_indices':ids})
   t=[vs[j] for j in ids];p=M.ccw([v[:2] for v in t]);out.append({'id':[name,i],'t':t,'poly':p,'plane':M.plane(t),'box':M.box(p)})
 return out

def annulus(mesh,emit,expected_vertices=64):
 vs=[tuple(M.q(x) for x in v) for v in mesh['vertices']];tris=[];directed=Counter();used=set()
 for idx,ids in enumerate(mesh['triangles']):
  M.B.tick('domain_triangles')
  if all(vs[i][2]==Q(161,2) for i in ids):
   poly=[vs[i][:2] for i in ids]
   if M.area(poly)>=0:raise M.Stop('UNPROVED',{'annulus_triangle':idx,'kind':'bottom orientation/degeneracy'})
   order=list(reversed(ids));p=[vs[i][:2] for i in order];tris.append({'source_triangle':idx,'indices':order,'poly':p});used.update(order)
   for a,b in zip(order,order[1:]+order[:1]):directed[a,b]+=1
 if len(tris)!=expected_vertices*2 or len(used)!=expected_vertices*2:raise M.Stop('UNPROVED',{'annulus_bottom_triangle_count':len(tris),'bottom_vertex_count':len(used)})
 if len({vs[i][:2] for i in used})!=len(used):raise M.Stop('UNPROVED',{'annulus':'distinct bottom IDs share XY; no welding permitted'})
 undirected=Counter()
 for (a,b),n in directed.items():undirected[tuple(sorted((a,b)))]+=n
 boundary={}
 for (a,b),n in undirected.items():
  if n==2:
   if directed[a,b]!=1 or directed[b,a]!=1:raise M.Stop('UNPROVED',{'annulus':'internal edge orientations'})
  elif n==1:
   u,v=(a,b) if directed[a,b] else (b,a)
   if u in boundary:raise M.Stop('UNPROVED',{'annulus':'branched boundary'})
   boundary[u]=v
  else:raise M.Stop('UNPROVED',{'annulus':'nonmanifold edge','edge':[a,b],'incidence':n})
 cycles=[];remaining=set(boundary)
 while remaining:
  start=min(remaining);seq=[];i=start
  while i not in seq:
   if i not in remaining or i not in boundary:raise M.Stop('UNPROVED',{'annulus':'broken boundary'})
   seq.append(i);remaining.remove(i);i=boundary[i]
  if i!=start:raise M.Stop('UNPROVED',{'annulus':'bad cycle'})
  cycles.append([vs[i][:2] for i in seq])
 if len(cycles)!=2 or any(len(p)!=expected_vertices for p in cycles):raise M.Stop('UNPROVED',{'annulus':'wrong two loops','counts':[len(p) for p in cycles]})
 outer=max(cycles,key=M.area);inner=min(cycles,key=M.area)
 if not M.area(outer)>0>M.area(inner):raise M.Stop('UNPROVED',{'annulus':'outer/inner winding'})
 inner_ccw=list(reversed(inner))
 for p in [outer,inner_ccw]:
  if any(M.cross(p[i-1],p[i],p[(i+1)%len(p)])<=0 for i in range(len(p))):raise M.Stop('UNPROVED',{'annulus':'nonconvex actual boundary'})
 for row in tris:
  p=row['poly']
  if any(M.cross(a,b,v)<0 for a,b in zip(outer,outer[1:]+outer[:1]) for v in p):raise M.Stop('UNPROVED',{'annulus':'triangle outside outer'})
  if M.area(M.clip(p,inner_ccw))>0:raise M.Stop('UNPROVED',{'annulus':'triangle fills original hole'})
 for k,a in enumerate(tris):
  for b in tris[k+1:]:
   M.B.tick('domain_pairs')
   if M.overlap(M.box(a['poly']),M.box(b['poly'])) and M.area(M.clip(a['poly'],b['poly']))>0:raise M.Stop('UNPROVED',{'annulus':'overlapping positive-area bottom triangles'})
 total=sum(M.area(t['poly']) for t in tris)
 if total!=M.area(outer)+M.area(inner):raise M.Stop('UNPROVED',{'annulus':'area mismatch'})
 emit({'type':'annulus_exact','triangles':tris,'outer_loop':outer,'inner_loop_clockwise':inner,'XY_area':total,'no_new_mesh':True})
 return tris,outer,inner_ccw,total

def build_envelope(sources,rectangle,emit):
 cells=[{'poly':rectangle,'owner':None}];rbox=M.box(rectangle);relevant=[]
 for src in sources:
  M.B.tick('source_visits')
  if not M.overlap(src['box'],rbox):continue
  relevant.append(src)
  if src['plane'] is None:continue
  domain=M.clip(src['poly'],rectangle)
  if M.area(domain)<=0:continue
  new=[]
  for cell in cells:
   M.B.tick('overlay_pairs');p=cell['poly']
   if not M.overlap(M.box(p),M.box(domain)):M.push(new,cell,'active_cells');continue
   cut=M.clip(p,domain)
   if M.area(cut)<=0:M.push(new,cell,'active_cells');continue
   for piece in M.difference(p,domain):M.push(new,{'poly':piece,'owner':cell['owner']},'active_cells')
   old=cell['owner']
   if old is None:M.push(new,{'poly':cut,'owner':src},'active_cells')
   else:
    diff=tuple(src['plane'][i]-old['plane'][i] for i in range(3))
    if diff==(0,0,0):M.push(new,{'poly':cut,'owner':old},'active_cells')
    else:
     for sign,owner in [(1,src),(-1,old)]:
      part=M.clip_line(cut,diff,sign)
      if M.area(part)>0:M.push(new,{'poly':part,'owner':owner},'active_cells');M.B.tick('fragments')
   if len(new)>M.B.limits['active_cells']:raise M.Stop('RESOURCE_STOP',{'active_cells_attempted':len(new),'cap':M.B.limits['active_cells']})
  cells=new
  if len(cells)>M.B.limits['active_cells']:raise M.Stop('RESOURCE_STOP',{'active_cells':len(cells)})
 if sum(M.area(c['poly']) for c in cells)!=M.area(rectangle):raise M.Stop('UNPROVED',{'envelope':'area does not partition enclosing rectangle'})
 for i,c in enumerate(cells):
  for other in cells[i+1:]:
   M.B.tick('cell_pairs')
   if M.overlap(M.box(c['poly']),M.box(other['poly'])) and M.area(M.clip(c['poly'],other['poly']))>0:raise M.Stop('UNPROVED',{'envelope':'overlapping cell interiors','cell':i})
  owner=c['owner'];dominated=0
  if owner:
   if M.area(M.clip(c['poly'],owner['poly']))!=M.area(c['poly']):raise M.Stop('UNPROVED',{'envelope':'owner does not cover cell'})
   for src in relevant:
    M.B.tick('dominance_pairs')
    if src['plane'] is None or not M.overlap(M.box(c['poly']),src['box']):continue
    cut=M.clip(c['poly'],src['poly'])
    if M.area(cut)<=0:continue # closed lower-dimensional strata are separately exact-max partitioned
    diff=tuple(owner['plane'][k]-src['plane'][k] for k in range(3))
    if any(M.lin(diff,v)<0 for v in cut):raise M.Stop('UNPROVED',{'envelope':'owner not highest','cell':i,'source':src['id']})
    dominated+=1
  emit({'type':'envelope_2D_cell','index':i,'poly':c['poly'],'owner':owner['id'] if owner else None,'plane':owner['plane'] if owner else None,'positive_area_dominance_checks':dominated,'boundary_policy':'separate closed-stratum highest-source proof'})
 return cells,relevant

def inside(p,domain):return all(M.cross(a,b,p)>=0 for a,b in zip(domain,domain[1:]+domain[:1]))
def domains_intersecting(p,domains):
 for index,d in enumerate(domains):
  M.B.tick('qualification_pairs')
  if M.overlap(M.box(p),M.box(d)):
   cut=M.clip(p,d)
   if cut and M.area(cut)>0:yield index,cut

def qualify_cells(cells,F,A,D,emit):
 for index,c in enumerate(cells):
  owner=c['owner'];p=c['poly']
  for label,domains,kinds in [('F',[F],['S_cap']),('A',A,['shell_below']),('F_A',[M.clip(t,F) for t in A],['upper_half']),('D',D,['upper_half','lower_thickness'])]:
   domains=[q for q in domains if q and M.area(q)>0]
   for k,cut in domains_intersecting(p,domains):
    if owner is None:raise M.Stop('UNPROVED',{'kind':'no positive-area valid source','domain':label,'cell':index,'poly':cut})
    for kind in kinds:M.check_polygon(cut,owner['plane'],kind,emit,{'cell':index,'source':owner['id'],'target':label,'target_piece':k})

# Complete highest-S closed strata. All affine source fibres are retained until exact event partitioning.
def cross2(a,b):return M.q(a[0]*b[1]-a[1]*b[0])
def merge_intervals(xs):
 out=[]
 for a,b in sorted(xs):
  if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(b,out[-1][1]))
  else:out.append((a,b))
 return out

def memberships(a,b,domains):return merge_intervals([x for p in domains if (x:=M.segment_interval(a,b,p)) is not None])
def in_intervals(t,ints):return any(a<=t<=b for a,b in ints)
def fibre_pieces(a,b,sources):
 direction=(b[0]-a[0],b[1]-a[1]);pieces=[];points=[]
 def append(target,value):
  if len(pieces)+len(points)>=M.B.limits['fibre_pieces_per_segment']:raise M.Stop('RESOURCE_STOP',{'fibre_pieces_attempted':len(pieces)+len(points)+1})
  target.append(value)
 for src in sources:
  M.B.tick('fibre_source_pairs')
  if not M.overlap(M.box([a,b]),src['box']):continue
  if src['plane'] is not None:
   interval=M.segment_interval(a,b,src['poly'])
   if interval is not None:append(pieces,(interval[0],interval[1],M.lin(src['plane'],a),M.lin(src['plane'],b)-M.lin(src['plane'],a),src['id']))
  else:
   for edge,(u,v) in enumerate(zip(src['t'],src['t'][1:]+src['t'][:1])):
    ed=(v[0]-u[0],v[1]-u[1]);delta=(u[0]-a[0],u[1]-a[1]);det=cross2(direction,ed);identity=src['id']+[edge]
    if det:
     t=M.q(cross2(delta,ed)/det);s=M.q(cross2(delta,direction)/det)
     if 0<=t<=1 and 0<=s<=1:append(points,(t,M.q(u[2]+s*(v[2]-u[2])),identity))
    elif cross2(delta,direction)==0:
     axis=0 if direction[0] else 1
     if not direction[axis]:raise M.Stop('EXECUTION_FAULT',{'fibre':'zero segment'})
     t0=M.q((u[axis]-a[axis])/direction[axis]);t1=M.q((v[axis]-a[axis])/direction[axis])
     if t0==t1:
      if 0<=t0<=1:append(points,(t0,max(u[2],v[2]),identity))
     else:
      lo=max(Q(0),min(t0,t1));hi=min(Q(1),max(t0,t1))
      if lo<=hi:
       slope=M.q((v[2]-u[2])/(t1-t0));intercept=M.q(u[2]-slope*t0);append(pieces,(lo,hi,intercept,slope,identity))
 if len(pieces)+len(points)>M.B.limits['fibre_pieces_per_segment']:raise M.Stop('RESOURCE_STOP',{'fibre_pieces':len(pieces),'point_pieces':len(points)})
 return pieces,points

def check_point(p,z,labels,emit,source):
 b=M.b_value(p[1]);tests=[]
 if labels['F']:tests.append(('S<=82.5',Q('82.5')-z))
 if labels['A']:tests.append(('b>=S',b-z))
 if labels['F'] and labels['A'] or labels['D']:tests.append(('b>=S+.5',b-z-Q('.5')))
 if labels['D']:tests.append(('S>=b-22.150',z-b+Q('22.150')))
 for kind,gap in tests:
  if gap<0:raise M.Stop('COUNTEREXAMPLE',{'closed_point':p,'S':z,'source':source,'condition':kind,'margin':gap})
 emit({'type':'closed_point_maximum','point':p,'S':z,'source':source,'target_membership':labels,'margins':tests})

def closed_segment(a,b,sources,F,A,D,emit,index):
 targets={'F':memberships(a,b,[F]),'A':memberships(a,b,A),'D':memberships(a,b,D)}
 if not any(targets.values()):return
 pieces,points=fibre_pieces(a,b,sources);events={Q(0),Q(1)}
 def add(t):
  if t not in events:
   if len(events)>=M.B.limits['events_per_segment']:raise M.Stop('RESOURCE_STOP',{'events_per_segment':len(events)})
   M.B.tick('closed_events');events.add(t)
 for lo,hi,c,m,n in pieces:add(lo);add(hi)
 for t,z,n in points:add(t)
 for ints in targets.values():
  for lo,hi in ints:add(lo);add(hi)
 if a[1]!=b[1]:
  for y in [-781,-773]:
   t=(y-a[1])/(b[1]-a[1])
   if 0<=t<=1:add(t)
 for i,u in enumerate(pieces):
  for v in pieces[i+1:]:
   M.B.tick('fibre_pair_events');lo=max(u[0],v[0]);hi=min(u[1],v[1]);den=u[3]-v[3]
   if lo<=hi and den:
    t=M.q((v[2]-u[2])/den)
    if lo<=t<=hi:add(t)
 events=sorted(events)
 for t in events:
  labels={k:in_intervals(t,w) for k,w in targets.items()}
  if not any(labels.values()):continue
  candidates=[(M.q(c+m*t),n) for lo,hi,c,m,n in pieces if lo<=t<=hi]+[(z,n) for tt,z,n in points if tt==t]
  p=tuple(M.q(a[k]+t*(b[k]-a[k])) for k in range(2))
  if not candidates:raise M.Stop('UNPROVED',{'kind':'missing valid source at closed point','segment':index,'point':p})
  z,n=max(candidates,key=lambda x:x[0]);check_point(p,z,labels,emit,n)
 for lo,hi in zip(events,events[1:]):
  if lo==hi:continue
  mid=(lo+hi)/2;labels={k:in_intervals(mid,w) for k,w in targets.items()}
  if not any(labels.values()):continue
  active=[v for v in pieces if v[0]<=mid<=v[1]]
  if not active:raise M.Stop('UNPROVED',{'kind':'missing valid source on open stratum','segment':index,'interval':[lo,hi]})
  owner=max(active,key=lambda v:v[2]+v[3]*mid);c,m=owner[2:4]
  for v in active:
   if any(c+m*t<v[2]+v[3]*t for t in [lo,hi]):raise M.Stop('UNPROVED',{'kind':'closed stratum affine owner not maximum'})
  p=[tuple(M.q(a[k]+t*(b[k]-a[k])) for k in range(2)) for t in [lo,hi]]
  axis=0 if b[0]!=a[0] else 1;coef=m/(b[axis]-a[axis]);pl=(coef,Q(0),c-coef*a[0]) if axis==0 else (Q(0),coef,c-coef*a[1])
  kinds=[]
  if labels['F']:kinds.append('S_cap')
  if labels['A']:kinds.append('shell_below')
  if labels['D'] or labels['F'] and labels['A']:kinds.append('upper_half')
  if labels['D']:kinds.append('lower_thickness')
  emit({'type':'closed_affine_maximum','segment':index,'endpoints':[a,b],'interval':[lo,hi],'height_intercept_slope':[c,m],'owner':owner[4],'active_pieces':len(active),'target_membership':labels})
  for kind in kinds:M.check_polygon(p,pl,kind,emit,{'closed_segment':index,'owner':owner[4]})

def all_closed(cells,sources,rectangle,F,A,D,emit):
 segments=set();isolated=set()
 def edge(a,b):
  it=M.segment_interval(a,b,rectangle)
  if it is None:return
  u,v=[tuple(M.q(a[k]+t*(b[k]-a[k])) for k in range(2)) for t in it]
  if u==v:
   if u not in isolated:M.B.tick('isolated_points');isolated.add(u)
  else:
   key=tuple(sorted([u,v]))
   if key not in segments:M.B.tick('closed_segments');segments.add(key)
 for p in [F]+A+D+[c['poly'] for c in cells]:
  for a,b in zip(p,p[1:]+p[:1]):edge(a,b)
 for src in sources:
  for a,b in zip(src['t'],src['t'][1:]+src['t'][:1]):edge(a[:2],b[:2])
 for i,(a,b) in enumerate(sorted(segments)):closed_segment(a,b,sources,F,A,D,emit,i)
 for p in sorted(isolated):
  # Any required isolated point is evaluated by a harmless full horizontal segment through it; complete fibres/events include that point.
  a=(rectangle[0][0],p[1]);b=(rectangle[1][0],p[1]);closed_segment(a,b,sources,F,A,D,emit,'isolated_'+str(p))
 emit({'type':'closed_strata_summary','segments':len(segments),'isolated_points':len(isolated),'policy':'all source projected edges, envelope edges and target boundaries; exact affine maximum events plus vertical-fibre points'})


def shell_check(shell,A,emit):
 for src in shell:
  for j,domain in enumerate(A):
   M.B.tick('shell_pairs')
   if not M.overlap(src['box'],M.box(domain)):continue
   if src['plane'] is not None:
    cut=M.clip(src['poly'],domain)
    if cut:M.check_polygon(cut,src['plane'],'shell_below',emit,{'shell_source':src['id'],'A_piece':j})
   else:
    for edge,(a,b) in enumerate(zip(src['t'],src['t'][1:]+src['t'][:1])):
     it=M.segment_interval(a[:2],b[:2],domain)
     if it is None:continue
     aa,bb=[tuple(M.q(a[k]+t*(b[k]-a[k])) for k in range(3)) for t in it]
     if aa[:2]==bb[:2]:
      gap=M.b_value(aa[1])-max(aa[2],bb[2])
      if gap<0:raise M.Stop('COUNTEREXAMPLE',{'shell':src['id'],'edge':edge,'point':aa[:2],'margin':gap})
      emit({'type':'shell_vertical_fibre','source':src['id'],'edge':edge,'point':aa[:2],'margin':gap})
     else:
      axis=0 if aa[0]!=bb[0] else 1;slope=(bb[2]-aa[2])/(bb[axis]-aa[axis]);pl=(slope,0,aa[2]-slope*aa[0]) if axis==0 else (0,slope,aa[2]-slope*aa[1])
      M.check_polygon([aa[:2],bb[:2]],pl,'shell_below',emit,{'shell_source':src['id'],'edge':edge,'A_piece':j})
 emit({'type':'shell_exclusion_scope','IDs':sorted({tuple(s['id'][:1]) for s in shell}),'claim':'b is at/above every represented original shell triangle fibre over complete A38; open meshes are not reclassified as closed physical solids; no new external/entry test'})

def highest_at_point(p,sources):
 candidates=[]
 for src in sources:
  M.B.tick('failure_source_checks')
  if not M.overlap(M.box([p]),src['box']):continue
  if src['plane'] is not None:
   if inside(p,src['poly']):candidates.append((M.lin(src['plane'],p),src['id']))
  else:
   for a,b in zip(src['t'],src['t'][1:]+src['t'][:1]):
    if a[:2]==b[:2]:
     if p==a[:2]:candidates.append((max(a[2],b[2]),src['id']))
    elif M.cross(a,b,p)==0:
     axis=0 if a[0]!=b[0] else 1;t=M.q((p[axis]-a[axis])/(b[axis]-a[axis]))
     if 0<=t<=1:candidates.append((M.q(a[2]+t*(b[2]-a[2])),src['id']))
 return max(candidates,key=lambda x:x[0]) if candidates else None

def qualify_negative_witness(error,sources):
 # An owner extension at a closed boundary may be lower than an isolated high fibre.
 # Never label that boundary point as a true lower-thickness counterexample without recomputing S.
 if error.kind!='COUNTEREXAMPLE' or error.detail.get('condition')!='lower_thickness':return error
 d=error.detail;p=d['xy'];poly=d['qualifying_polygon'];centroid=tuple(sum(v[k] for v in poly)/len(poly) for k in range(2))
 destinations=[centroid]+[tuple((centroid[k]+v[k])/2 for k in range(2)) for v in poly[:3]]
 for depth in range(65):
  for target in destinations:
   M.B.tick('failure_witness_attempts');factor=Q(0) if depth==0 else Q(1,2**depth)
   xy=tuple(M.q(p[k]+factor*(target[k]-p[k])) for k in range(2));actual=highest_at_point(xy,sources)
   if actual is not None and actual[0]<M.b_value(xy[1])-Q('22.150'):
    d.update(actual_highest_S=actual[0],actual_source=actual[1],actual_counterexample_xy=xy,actual_margin=actual[0]-M.b_value(xy[1])+Q('22.150'));return error
 return M.Stop('UNPROVED',{'reason':'negative boundary owner extension found but complete-S witness not localized within fixed finite bound','owner_extension_evidence':d})
