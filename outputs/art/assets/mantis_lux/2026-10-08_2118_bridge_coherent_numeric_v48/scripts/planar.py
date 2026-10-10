"""Exact segment DCEL and B46 canonical weak-polygon ears. No input loading."""
from functools import cmp_to_key
from exact_math import *

def canonical(r):
 if not r:return []
 candidates=[r[i:]+r[:i] for i,p in enumerate(r) if p==min(r)]
 return min(candidates)

def side_point(a,b,segments,left=True):
 m=mul(add(a,b),Q(1,2));d=sub(b,a);v=(-d[1],d[0]) if left else (d[1],-d[0]);steps=[Q(1)]
 for c,e in segments:
  u=sub(e,c);den=cross(u,v)
  if den:
   t=-cross(u,sub(m,c))/den
   if t>0:steps.append(t)
 return add(m,mul(v,min(steps)/2))

def direction_cmp(a,b):
 def half(v):return 0 if v[1]>0 or (v[1]==0 and v[0]>=0) else 1
 ha,hb=half(a),half(b)
 if ha!=hb:return -1 if ha<hb else 1
 cr=cross(a,b)
 return -1 if cr>0 else (1 if cr<0 else 0)

def arrange(domain,segments,isolated,E):
 """Segment arrangement only; no extension of support lines into structural h."""
 E.progress('bridge_parameter_arrangement')
 segs=[(sid,a,b) for sid,a,b in segments if a!=b];nodes={}
 for sid,a,b in segs:
  for p in (a,b):
   if p not in nodes:E.reserve('events');nodes[p]=set()
   nodes[p].add(sid)
 split=[{a,b} for sid,a,b in segs]
 boxes={i:bbox([a,b]) for i,(_,a,b) in enumerate(segs)}
 def leaf(i,j):
  sid,a,b=segs[i];tid,c,d=segs[j];hits=intersections(a,b,c,d)
  for p in hits:
   if p not in nodes:E.reserve('events');nodes[p]=set()
   nodes[p].update((sid,tid));split[i].add(p);split[j].add(p)
  return {'intersection':hits,'source_ids':[sid,tid]}
 order=sorted(boxes,key=lambda i:tuple(sum(v) for v in boxes[i]))
 pair_tree(order,order,boxes,boxes,lambda r:E.emit('parameter_segment_pair_coverage',r),leaf,E.reserve,'parameter_arrangement',True)
 for pid,p in isolated:
  if p not in nodes:E.reserve('events');nodes[p]=set()
  nodes[p].add(pid)
  for i,(_,a,b) in enumerate(segs):
   E.reserve('pair_leaves_parameter_arrangement')
   if between(p,a,b):split[i].add(p)
 edge_sources={};adj={}
 for (sid,a,b),ss in zip(segs,split):
  seq=sorted(ss,key=lambda p:dot(sub(p,a),sub(b,a)))
  for u,v in zip(seq,seq[1:]):
   key=tuple(sorted((u,v)))
   if key not in edge_sources:E.reserve('edge_segments');edge_sources[key]=set()
   edge_sources[key].add(sid);adj.setdefault(u,set()).add(v);adj.setdefault(v,set()).add(u)
  E.emit('parameter_support_edges',{'id':sid,'endpoints':[a,b],'ordered_nodes':seq})
 order={p:sorted(ns,key=cmp_to_key(lambda x,y:direction_cmp(sub(x,p),sub(y,p)))) for p,ns in adj.items()}
 directed={(a,b) for a,ns in adj.items() for b in ns};cycles=[]
 while directed:
  start=min(directed);a,b=start;cycle=[]
  while True:
   E.tick();E.check((a,b) in directed,'PROOF_INCOMPLETE','DCEL_repeated_halfedge',{'start':start,'edge':[a,b]})
   directed.remove((a,b));cycle.append(a);ns=order[b];k=ns.index(a);c=ns[(k-1)%len(ns)];a,b=b,c
   if (a,b)==start:break
  ar=area(cycle)
  if ar==0:
   E.emit('parameter_zero_strata',{'cycle':cycle,'dimension':'line_or_point','sources':[sorted(edge_sources.get(tuple(sorted((a,b))),[])) for a,b in edges(cycle)]});continue
  E.reserve('events');cycles.append(canonical(cycle))
 positives=[r for r in cycles if area(r)>0 and locate(side_point(r[0],r[1],list(edge_sources)),domain)>=0]
 atoms=[{'outer':r,'holes':[]} for r in positives]
 for r in [r for r in cycles if area(r)<0]:
  p=side_point(r[0],r[1],list(edge_sources))
  if locate(p,domain)<0:continue
  choices=[a for a in atoms if locate(p,a['outer'])==1]
  E.check(bool(choices),'PROOF_INCOMPLETE','DCEL_hole_owner_missing',{'ring':r,'left_point':p})
  min(choices,key=lambda a:abs(area(a['outer'])))['holes'].append(r)
 for a in atoms:a['holes'].sort(key=lambda r:tuple(r))
 atoms.sort(key=lambda a:(a['outer'],a['holes']))
 for i,a in enumerate(atoms):a['id']=i
 E.check(sum(area(a['outer'])+sum(area(h) for h in a['holes']) for a in atoms)==abs(area(domain)),'PROOF_INCOMPLETE','parameter_arrangement_area',{'atoms':len(atoms),'domain':domain})
 return atoms,nodes,edge_sources

def strict_ears(outer,holes,heights,protected,E,atom_id=0):
 """Frozen numeric lexicographic bridge/ear selection, existing nodes only."""
 outer=canonical(outer if area(outer)>0 else list(reversed(outer)))
 holes=sorted([canonical(h if area(h)<0 else list(reversed(h))) for h in holes])
 def occ(p,ri,i,bi=0,di=0):return {'p':p,'key':(atom_id,ri,i,bi,di)}
 walk=[occ(p,0,i) for i,p in enumerate(outer)];seams=[]
 for ri,h in enumerate(holes,1):
  choices=[]
  for i,o in enumerate(walk):
   for j,p in enumerate(h):
    a=o['p'];b=p
    if a==b:continue
    mid=mul(add(a,b),Q(1,2))
    if not covers(mid,[outer]+holes):continue
    bad=False
    for loop in [[o['p'] for o in walk]]+holes:
     for c,d in edges(loop):
      E.reserve('pair_leaves_ear_visibility')
      if any(x not in (a,b) for x in intersections(a,b,c,d)):bad=True;break
     if bad:break
    if not bad:choices.append(((a,b,o['key'],(atom_id,ri,j,0,0)),i,j))
  E.check(bool(choices),'PROOF_INCOMPLETE','EAR_HOLE_BRIDGE_UNAVAILABLE',{'atom':atom_id,'hole':ri})
  key,i,j=min(choices);hwalk=[occ(h[k],ri,k) for k in list(range(j,len(h)))+list(range(j))];a=walk[i]
  back_b=occ(h[j],ri,j,ri,1);back_a=occ(a['p'],a['key'][1],a['key'][2],ri,1)
  walk=walk[:i+1]+hwalk+[back_b,back_a]+walk[i+1:];seams.append((key[0],key[1]))
  E.emit('ear_hole_connections',{'atom':atom_id,'hole':ri,'selected_key':key,'candidate_keys':[x[0] for x in sorted(choices)]})
 def removable(i):
  b=walk[i]['p'];a=walk[i-1]['p'];c=walk[(i+1)%len(walk)]['p']
  if b in protected or a==c or b in (a,c) or not between(b,a,c):return False
  k=next(k for k in range(2) if a[k]!=c[k]);s=(b[k]-a[k])/(c[k]-a[k])
  return heights[b]==heights[a]+s*(heights[c]-heights[a])
 while len(walk)>3:
  opts=[(o['p'],o['key'],i) for i,o in enumerate(walk) if removable(i)]
  if not opts:break
  _,_,i=min(opts);E.emit('ear_collinear_removal',{'atom':atom_id,'occurrence':walk[i],'retained_in_edge_ledger':True});walk.pop(i)
 out=[]
 while len(walk)>3:
  choices=[];rejections=[]
  for i,b in enumerate(walk):
   a,c=walk[i-1],walk[(i+1)%len(walk)];t=[a['p'],b['p'],c['p']];reason=None
   if area(t)<=0:reason='nonpositive_area'
   elif any(o['p'] not in t and locate(o['p'],t)>=0 for o in walk):reason='node_inside_or_retained_on_chord'
   elif not covers(mul(tuple(sum(p[k] for p in t) for k in range(2)),Q(1,3)),[outer]+holes):reason='triangle_outside_atom'
   else:
    for u,v in edges([o['p'] for o in walk]):
     if any(p not in (t[0],t[2]) for p in intersections(t[0],t[2],u,v)) and (u,v) not in [(t[0],t[1]),(t[1],t[2])]:reason='chord_crosses_boundary';break
   key=(b['p'],a['p'],c['p'],b['key'],a['key'],c['key'])
   if reason:rejections.append({'key':key,'reason':reason})
   else:choices.append((key,i,t))
  E.check(bool(choices),'PROOF_INCOMPLETE','EAR_CONSTRUCTION_INCOMPLETE',{'atom':atom_id,'walk':walk,'rejections':rejections})
  key,i,t=min(choices);E.reserve('proof_triangles');out.append(t)
  E.emit('h_ear_sequence',{'atom':atom_id,'selected_key':key,'valid_keys':[x[0] for x in sorted(choices)],'rejections':rejections,'triangle':t});walk.pop(i)
 if len(walk)==3:
  t=[o['p'] for o in walk];E.check(area(t)>0,'PROOF_INCOMPLETE','EAR_FINAL_DEGENERATE',{'atom':atom_id,'triangle':t});E.reserve('proof_triangles');out.append(t)
 E.check(sum(area(t) for t in out)==area(outer)+sum(area(h) for h in holes),'PROOF_INCOMPLETE','EAR_DOMAIN_COVER',{'atom':atom_id})
 return out
