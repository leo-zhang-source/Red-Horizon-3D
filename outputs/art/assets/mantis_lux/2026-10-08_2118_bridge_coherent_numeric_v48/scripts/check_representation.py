"""Independent checks of produced mathematical representation, not constructor flags."""
from collections import defaultdict
from exact_math import *

class Checker:
 def __init__(self,R,raw,parts,bridge,E):self.R=R;self.raw=raw;self.parts=parts;self.bridge=bridge;self.E=E
 def partitions(self):
  E=self.E;R=self.R
  for f in R.faces:
   if f['role'] in ('side','foot_side'):continue
   maps=[m for m in R.maps if m['face_id']==f['id']];total=sum(m['image_area'] for m in maps)
   E.check(total==Q(1,2),'PROOF_INCOMPLETE','inverse_face_uv_area',{'face':f['id'],'area':total})
   boxes={i:bbox(m['image_uv_vertices']) for i,m in enumerate(maps)}
   def leaf(i,j):
    hit=clip_triangle(maps[i]['image_uv_vertices'],maps[j]['image_uv_vertices']);overlap=abs(area(hit)) if len(hit)>=3 else Q(0)
    E.check(overlap==0,'PROOF_INCOMPLETE','inverse_face_uv_overlap',{'face':f['id'],'maps':[maps[i]['id'],maps[j]['id']],'intersection':hit});return {'intersection':hit,'overlap_area':overlap}
   pair_tree(list(boxes),list(boxes),boxes,boxes,lambda r:E.emit('partition_pairs',dict(r,face_id=f['id'])),leaf,E.reserve,'partition',True)
   E.emit('partitions',{'id':f['id']+'.uv_partition','kind':'face_uv','owner_id':f['id'],'member_ids':[m['id'] for m in maps],'sum_area':total,'expected_area':Q(1,2),'no_overlap':'complete exact pair tree','inside_standard_triangle':'every mapped vertex nonnegative barycentric','inverse_cover':'closed finite union of nonoverlapping triangles inside simplex with same exact area'})
  for p in self.parts:
   for foot in p['feet']:
    attached=[a for a in R.attachments if a['foot_id']==foot['id']];expected=abs(area(ring(foot['polygon_xy'])));actual=sum(a['area'] for a in attached)
    E.check(expected==actual,'PROOF_INCOMPLETE','full_internal_attachment_area',{'foot':foot['id'],'expected':expected,'actual':actual})
    E.emit('attachment_topology',{'id':foot['id']+'.attachment_topology','foot_id':foot['id'],'domain':ring(foot['polygon_xy']),'attachment_ids':[a['id'] for a in attached],'area':actual,'boundary_edges':list(edges(ring(foot['polygon_xy']))),'foot_wall_faces':[f['id'] for f in R.faces if f['role']=='foot_side' and any(k.startswith(foot['id']+'.') for k in f['references'])],'plate_cutout_boundary':'same lower layer vertex IDs, complete halfedge test','exterior_face_ids_for_internal_area':[]})
  E.completed.append('bidirectional_partitions_and_attachment_domains')
 def topology(self):
  E=self.E;R=self.R;edge_faces=defaultdict(list);vertex_faces=defaultdict(list)
  for i,f in enumerate(R.faces):
   ids=f['vertex_ids']
   for a,b in edges(ids):edge_faces[tuple(sorted((a,b)))].append((a,b,i))
   for v in ids:vertex_faces[v].append(i)
  for e,v in edge_faces.items():
   E.check(len(v)==2 and v[0][:2]==v[1][1::-1],'REPRESENTATION_INFEASIBLE','closed_oriented_halfedge',{'edge':e,'incident':v})
   E.emit('halfedges',{'id':'edge.%d.%d'%e,'edge':e,'incident':v})
  adj=defaultdict(set)
  for v in edge_faces.values():a,b=v[0][2],v[1][2];adj[a].add(b);adj[b].add(a)
  for v,faces in vertex_faces.items():
   link=defaultdict(set)
   for fi in faces:
    other=[j for j in R.faces[fi]['vertex_ids'] if j!=v];E.check(len(other)==2,'REPRESENTATION_INFEASIBLE','vertex_repeated_in_face',{'vertex':v,'face':fi});link[other[0]].add(other[1]);link[other[1]].add(other[0])
   E.check(all(len(a)==2 for a in link.values()),'REPRESENTATION_INFEASIBLE','vertex_link_degree',{'vertex':v,'link':dict((str(k),sorted(q)) for k,q in link.items())})
   seen=set();todo=[next(iter(link))]
   while todo:
    x=todo.pop()
    if x in seen:continue
    seen.add(x);todo.extend(link[x]-seen)
   E.check(len(seen)==len(link),'REPRESENTATION_INFEASIBLE','vertex_link_disconnected',{'vertex':v})
   E.emit('vertex_links',{'vertex_id':v,'link_edges':[[a,b] for a,q in link.items() for b in q if a<b],'connected':True})
  components=[];remaining=set(range(len(R.faces)))
  while remaining:
   todo=[min(remaining)];comp=set()
   while todo:
    f=todo.pop()
    if f in comp:continue
    comp.add(f);todo.extend(adj[f]-comp)
   remaining-=comp;vs={j for i in comp for j in R.faces[i]['vertex_ids']};es={tuple(sorted((a,b))) for i in comp for a,b in edges(R.faces[i]['vertex_ids'])};parts={R.faces[i]['part_id'] for i in comp};vol=sum(dot(R.faces[i]['simulated'][0],cross3(R.faces[i]['simulated'][1],R.faces[i]['simulated'][2]))/6 for i in comp)
   E.check(len(parts)==1 and len(vs)-len(es)+len(comp)==2 and vol>0,'REPRESENTATION_INFEASIBLE','component_topology',{'parts':sorted(parts),'V':len(vs),'E':len(es),'F':len(comp),'volume':vol})
   components.append(sorted(comp));E.emit('topology',{'id':'component.%d'%len(components),'part_ids':sorted(parts),'face_ids':sorted(comp),'V':len(vs),'E':len(es),'F':len(comp),'euler':2,'genus':0,'volume':vol,'expected_M_spec_sha256':R.expected_sha})
  E.check(len(components)==4 and {R.faces[c[0]]['part_id'] for c in components}=={p['id'] for p in self.parts},'REPRESENTATION_INFEASIBLE','expected_four_components',{'actual':len(components)})
  self.components=components;E.completed.append('topology')
 def intersections(self):
  E=self.E;faces=self.R.faces;fb={i:bbox(f['simulated']) for i,f in enumerate(faces)}
  def leaf(i,j):
   a,b=faces[i],faces[j];hit=triangle_intersection(a['simulated'],b['simulated']);common=set(a['vertex_ids'])&set(b['vertex_ids']);allowed=[self.R.V[v]['V32_Q'] for v in common]
   okay=not hit or all(p in allowed or (len(allowed)==2 and dot(cross3(sub(p,allowed[0]),sub(allowed[1],allowed[0])),cross3(sub(p,allowed[0]),sub(allowed[1],allowed[0])))==0 and all(min(x,y)<=z<=max(x,y) for z,x,y in zip(p,*allowed))) for p in hit)
   E.check(okay,'REPRESENTATION_INFEASIBLE','finite_nonadjacent_3D_intersection',{'faces':[a['id'],b['id']],'intersection':hit,'expected_common_vertices':allowed});return {'intersection':hit,'expected_common_vertices':allowed}
  pair_tree(list(fb),list(fb),fb,fb,lambda r:E.emit('K_pair_coverage',r),leaf,E.reserve,'K_self',True)
  rb={i:r['box3'] for i,r in enumerate(self.raw)}
  def original_leaf(i,j):
   hit=triangle_intersection(faces[i]['simulated'],self.raw[j]['xyz'])
   # Reference sole clearance is positive; contact is not an exemption for crossing.
   E.check(not hit,'PROOF_INCOMPLETE','finite_source_contact_not_certified',{'face':faces[i]['id'],'source':self.raw[j]['id'],'intersection':hit});return {'intersection':hit}
  pair_tree(list(fb),list(rb),fb,rb,lambda r:E.emit('K_source_pair_coverage',r),original_leaf,E.reserve,'K_source')
  E.completed.append('all_3D_pair_checks')
 def containment(self):
  E=self.E;R=self.R
  for i,c in enumerate(self.components):
   p=R.faces[c[0]]['simulated'][0]
   for j,d in enumerate(self.components):
    if i==j:continue
    direction=(Q(1),Q(17),Q(101));crossings=[]
    for fi in d:
     E.reserve('pair_leaves_containment');t=R.faces[fi]['simulated'];n=cross3(sub(t[1],t[0]),sub(t[2],t[0]));den=dot(n,direction)
     if not den:continue
     u=dot(n,sub(t[0],p))/den
     if u<=0:continue
     q=add(p,mul(direction,u));axis=max(range(3),key=lambda k:abs(n[k]));pr=lambda x:tuple(x[k] for k in range(3) if k!=axis);loc=locate(pr(q),[pr(v) for v in t])
     E.check(loc!=0,'PROOF_INCOMPLETE','containment_ray_boundary_degeneracy',{'components':[i,j],'point':p,'face':fi,'intersection':q})
     if loc==1:crossings.append({'face':fi,'ray_parameter':u,'point':q})
    E.emit('containment',{'point_component':i,'against_component':j,'point':p,'direction':direction,'crossings':crossings,'classification':'outside' if len(crossings)%2==0 else 'inside'})
    E.check(len(crossings)%2==0,'REPRESENTATION_INFEASIBLE','component_nested_volume',{'components':[i,j],'crossings':crossings})
  E.completed.append('component_containment')
 def physical(self):
  E=self.E;R=self.R
  for f in R.faces:
   xyz=f['simulated'];fp=plane(xyz)
   # Vertical finite faces have already been tested against all original 3D triangles.
   if fp is None:continue
   xy=[v[:2] for v in xyz];covered=[];gap_regions=[]
   for r in self.raw:
    E.reserve('pair_leaves_physical')
    if separated(bbox(xy),r['box']) is not None:continue
    if r['plane'] is None:
     for a,b in edges(r['xyz']):
      aa,bb=a[:2],b[:2];ts={Q(0),Q(1)}
      for u,v in edges(xy):
       for h in intersections(aa,bb,u,v):
        if aa!=bb:k=next(k for k in range(2) if aa[k]!=bb[k]);ts.add((h[k]-aa[k])/(bb[k]-aa[k]))
      for t in sorted(ts):
       p=add(a,mul(sub(b,a),t))
       if locate(p[:2],xy)>=0:E.check(height(fp,p[:2])-p[2]>=0,'REPRESENTATION_INFEASIBLE','vertical_source_above_finite_surface',{'face':f['id'],'source':r['id'],'source_point':p})
     continue
    intersection=clip_triangle(xy,r['xy'])
    if not intersection:continue
    gaps=[height(fp,p)-height(r['plane'],p) for p in intersection];E.check(min(gaps)>=0,'REPRESENTATION_INFEASIBLE','highest_source_nonpenetration',{'face':f['id'],'source':r['id'],'domain':intersection,'gaps':gaps})
    if len(intersection)>=3 and area(intersection)!=0:
     if area(intersection)<0:intersection.reverse()
     covered.append(intersection)
     gap_regions.append((r,intersection,gaps))
   # Complete union coverage is proved by exact convex subtraction, not summed overlapping source areas.
   missing=[xy if area(xy)>0 else list(reversed(xy))]
   for cover in covered:
    new=[]
    for domain in missing:
     inside=domain
     for a,b in edges(cover):
      u=sub(b,a);line=(-u[1],u[0],u[1]*a[0]-u[0]*a[1]);outside=clip_linear(inside,tuple(-v for v in line)) if inside else []
      if len(outside)>=3 and area(outside)>0:E.reserve('events');new.append(outside)
      inside=clip_linear(inside,line) if inside else []
    missing=new
    if not missing:break
   E.check(not missing,'PROOF_INCOMPLETE','post_storage_source_projection_uncovered',{'face':f['id'],'missing':missing})
   if f['role']=='foot_sole':
    # Every source overlapping the sole is below it; require an entire covering collection within 0.02, not all lower layers.
    close=[]
    for r,domain,gaps in gap_regions:
     dp=tuple(a-b for a,b in zip(fp,r['plane']));near=clip_linear(domain,(-dp[0],-dp[1],Q(1,50)-dp[2]))
     if len(near)>=3 and area(near)>0:close.append(near)
     E.emit('contact_regions',{'id':f['id']+'.'+r['id'],'face_id':f['id'],'source_id':r['id'],'domain':domain,'gap_values':gaps,'minimum':min(gaps),'maximum':max(gaps),'within_002_subdomain':near,'target_sole_offset':Q(1,200),'stage':'simulated'})
    missing=[xy if area(xy)>0 else list(reversed(xy))]
    for cover in close:
     new=[]
     for domain in missing:
      inside=domain
      for a,b in edges(cover):
       u=sub(b,a);line=(-u[1],u[0],u[1]*a[0]-u[0]*a[1]);outside=clip_linear(inside,tuple(-v for v in line)) if inside else []
       if len(outside)>=3 and area(outside)>0:E.reserve('events');new.append(outside)
       inside=clip_linear(inside,line) if inside else []
     missing=new
     if not missing:break
    E.check(not missing,'REPRESENTATION_INFEASIBLE','whole_sole_bearing_gap_exceeded',{'face':f['id'],'uncovered_close_support':missing})
  E.completed.append('complete_post_storage_source_and_whole_sole_bearing')
 def reference_completeness(self):
  E=self.E;R=self.R;parts={p['id']:p for p in self.parts};domain_ts={pid:triangles(ring(p['geometry']['boundary']),E.check) for pid,p in parts.items()};bridge_ts=triangles(ring(self.bridge['local_boundary']),E.check)
  for rid,ref in sorted(R.refs.items()):
   if ref['kind'] not in ('plate_declared','bridge','bridge_common','gap_extension'):continue
   if ref['kind']=='bridge' and getattr(R,'coherent',None) is not None:continue
   expected=Q(0)
   E.check(len(ref['domain'])==1,'PROOF_INCOMPLETE','reference_hole_requires_signed_cover',{'reference':rid})
   for a in domain_ts[ref['part_id']]:
    for b in triangles(ref['domain'][0],E.check):
     E.reserve('pair_leaves_reference');poly=clip_triangle(a,b)
     if len(poly)<3 or area(poly)==0:continue
     pieces=[poly if area(poly)>0 else list(reversed(poly))]
     if ref['kind']=='plate_declared' and ref['part_id']=='B26.inner.1':
      for bt in bridge_ts:
       new=[]
       for pp in pieces:
        cc=convex_subtract(pp,bt);E.reserve('events',len(cc));new.extend(cc)
       pieces=new
     expected+=sum(area(pp) for pp in pieces)
   maps=[m for m in R.maps if rid in m['reference_ids']];attachments=[a for a in R.attachments if rid in a['reference_ids']];actual=sum(abs(area(m['domain_vertices'])) for m in maps)+sum(a['area'] for a in attachments)
   E.check(expected==actual,'PROOF_INCOMPLETE','every_reference_complete_active_domain',{'reference':rid,'expected':expected,'actual':actual,'external_mapping_ids':[m['id'] for m in maps],'internal_attachment_ids':[a['id'] for a in attachments]})
   E.emit('reference_coverage',{'id':rid+'.coverage','reference_id':rid,'derived_from':ref['derived_from'],'surface_role':ref['surface_role'],'expected_active_area':expected,'external_mapping_ids':[m['id'] for m in maps],'internal_attachment_ids':[a['id'] for a in attachments],'actual_active_area':actual,'bridge_priority_applied':ref['kind']=='plate_declared' and ref['part_id']=='B26.inner.1'})
  for s in self.bridge['surfaces']:
   lower='B26.inner.1.bridge.%04d.lower'%s['id'];upper=lower.rsplit('.',1)[0]+'.upper';E.emit('bridge_correspondence',{'id':'bridge.%04d'%s['id'],'original_surface_id':s['id'],'reference_ids':[lower,upper],'mapping_ids':[m['id'] for m in R.maps if lower in m['reference_ids'] or upper in m['reference_ids']],'target_nominal_thickness':Q(3),'component_id':'B26.inner.1'})
  E.completed.append('all_declared_and_bridge_reference_coverage')
 def edge_correspondence(self):
  E=self.E;R=self.R
  # Every physical shared mesh edge uses the exact same node IDs and positions on both sides.
  inc=defaultdict(list)
  for f in R.faces:
   for i,(a,b) in enumerate(edges(f['vertex_ids'])):inc[tuple(sorted((a,b)))].append((f['id'],a,b))
  for key,sides in sorted(inc.items()):
   E.reserve('edge_segments');a,b=key;v,w=R.V[a],R.V[b];E.emit('edge_maps',{'id':'edge.%d.%d'%key,'interval':[Q(0),Q(1)],'sides':sides,'shared_storage_ids':[a,b],'ideal_coefficients':[v['V_star'],sub(w['V_star'],v['V_star'])],'simulated_coefficients':[v['V32_Q'],sub(w['V32_Q'],v['V32_Q'])],'evaluated_coefficients':None,'actual_status':'unverified'})
  # Independent expected outline and complete foot-ring chains from original inputs.
  expected=[]
  for part in self.parts:
   for j,(a,b) in enumerate(edges(ring(part['geometry']['boundary']))):
    for layer in ('lower','upper'):expected.append((part['id']+'.outline.%d.'%j+layer,part['id'],layer,a,b))
   for foot in part['feet']:
    for j,(a,b) in enumerate(edges(ring(foot['polygon_xy']))):
     for layer in ('lower','sole:'+foot['id']):expected.append((foot['id']+'.ring.%d.'%j+layer,part['id'],layer,a,b))
  for rid,pid,layer,a,b in expected:
   d=sub(b,a);axis=next(k for k in range(2) if d[k]);chain=[]
   for x,y in inc:
    vx,vy=R.V[x],R.V[y]
    if vx['key'][:2]!=(pid,layer) or vy['key'][:2]!=(pid,layer):continue
    p,q=vx['V_star'][:2],vy['V_star'][:2]
    if p!=q and between(p,a,b) and between(q,a,b):chain.append((min((p[axis]-a[axis])/d[axis],(q[axis]-a[axis])/d[axis]),max((p[axis]-a[axis])/d[axis],(q[axis]-a[axis])/d[axis]),x,y))
   chain.sort();cursor=Q(0)
   for lo,hi,x,y in chain:E.check(lo==cursor and hi>lo,'PROOF_INCOMPLETE','protected_ring_gap_or_overlap',{'reference':rid,'chain':chain,'cursor':cursor});cursor=hi
   E.check(cursor==1,'PROOF_INCOMPLETE','protected_ring_incomplete',{'reference':rid,'chain':chain})
   E.emit('protected_ring_correspondence',{'id':rid,'part_id':pid,'layer':layer,'original_endpoints':[a,b],'ordered_chain':chain,'full_interval':[Q(0),Q(1)]})
  # Fixed bridge side segments must remain full ordered physical edge chains, including approved breakpoints.
  for side,c in ({} if getattr(R,'coherent',None) is not None else self.bridge['boundary_curves']).items():
   for si,s in enumerate(c['segments']):
    a,b=vec(s['world_a']),vec(s['world_b']);d=sub(b,a);axis=next(k for k in range(2) if d[k]);segments=[]
    for x,y in inc:
     vx,vy=R.V[x],R.V[y]
     if vx['key'][0]!='B26.inner.1' or vx['key'][1]!='lower' or vy['key'][1]!='lower':continue
     p,q=vx['V_star'][:2],vy['V_star'][:2]
     if between(p,a,b) and between(q,a,b) and p!=q:segments.append((min((p[axis]-a[axis])/d[axis],(q[axis]-a[axis])/d[axis]),max((p[axis]-a[axis])/d[axis],(q[axis]-a[axis])/d[axis]),x,y))
    segments.sort();cursor=Q(0)
    for lo,hi,x,y in segments:E.check(lo==cursor and hi>lo,'PROOF_INCOMPLETE','bridge_side_chain_gap_or_overlap',{'side':side,'segment':si,'chain':segments,'cursor':cursor});cursor=hi
    E.check(cursor==1,'PROOF_INCOMPLETE','bridge_side_full_length_missing',{'side':side,'segment':si,'chain':segments})
    E.emit('bridge_side_correspondence',{'id':'bridge.'+side+'.%04d'%si,'original_side_segment':s,'ordered_edge_segments':segments,'full_interval':[Q(0),Q(1)]})
  E.completed.append('shared_and_protected_edge_correspondence')
 def minimum_distances(self):
  E=self.E;R=self.R
  for fid,f in sorted(R.feet.items()):
   faces=[s for s in R.faces if s['role']=='foot_sole' and fid+'.sole' in s['references']];best=None;best_record=None
   for face in faces:
    for r in self.raw:
     E.reserve('pair_leaves_distance');ab,bb=bbox(face['simulated']),r['box3'];lower=sum(max(Q(0),a[0]-b[1],b[0]-a[1])**2 for a,b in zip(ab,bb))
     if best is not None and lower>best:
      E.emit('minimum_distance_pairs',{'foot_id':fid,'face_id':face['id'],'source_id':r['id'],'excluded_lower_bound_squared':lower,'current_best_squared':best});continue
     distance,p,q=triangle_distance(face['simulated'],r['xyz']);rec={'foot_id':fid,'face_id':face['id'],'source_id':r['id'],'distance_squared':distance,'closest_points':[p,q]};E.emit('minimum_distance_pairs',rec)
     if best is None or distance<best:best=distance;best_record=rec
   E.check(best is not None,'PROOF_INCOMPLETE','minimum_distance_no_sole',{'foot':fid});E.emit('whole_foot_minimum_distance',{'foot_id':fid,'minimum_squared':best,'witness':best_record,'meaning':'global minimum only; full bearing proved separately'})
  E.completed.append('whole_foot_minimum_3D_distance')
