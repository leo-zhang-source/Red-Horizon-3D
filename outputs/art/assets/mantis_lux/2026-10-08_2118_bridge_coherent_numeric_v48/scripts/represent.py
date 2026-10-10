"""Finite mathematical surface and exact domain-to-face certificates; no model/export files."""
from collections import defaultdict
from exact_math import *
from atlas import merge_rings,triangulate_region

class Representation:
 def __init__(self,E,refs,feet,expected_sha,coherent=None):
  self.coherent=coherent;self.E=E;self.refs=refs;self.feet=feet;self.expected_sha=expected_sha;self.V=[];self.faces=[];self.node={};self.proposals=defaultdict(list);self.plan=[];self.maps=[];self.attachments=[];self.virtual=[]
 def candidate_height(self,field,xy):
  if field[0]=='common_region':return self.coherent.W(xy)+Q(field[2])
  return height(field,xy)
 def choose_nomination(self,key,choices):
  pid,layer,xy=key
  if self.coherent is not None and pid=='B26.inner.1' and layer in ('lower','upper') and locate(xy,self.coherent.L)>=0:
   return 'B46.common_G', (xy[0],xy[1],self.coherent.W(xy)+(Q(3) if layer=='upper' else Q(0)))
  return min(choices,key=lambda q:q[0])
 def region_triangles(self,g,protected):
  if g['field'][0]!='common_region':return triangulate_region(g['loops'],self.E,protected)
  from planar import strict_ears,canonical
  loops=g['loops'];outers=sorted([canonical(r) for r in loops if area(r)>0]);holes=[canonical(r) for r in loops if area(r)<0];out=[]
  for i,outer in enumerate(outers):
   hs=[h for h in holes if locate(h[0],outer)>0];points={p for r in [outer]+hs for p in r};heights={p:self.candidate_height(g['field'],p) for p in points}
   out.extend(strict_ears(outer,hs,heights,protected,self.E,i))
  return out
 def nominate(self,key,xyz,rid):
  if key not in self.proposals:self.E.reserve('finite_vertices')
  self.E.reserve('events');self.proposals[key].append((rid,xyz))
 def face(self,keys,role,part,refs,parameter_triangle=None):
  self.E.reserve('finite_triangles');self.plan.append({'keys':keys,'role':role,'part_id':part,'references':refs,'parameter_triangle':parameter_triangle})
 def add_part(self,p,cells,bridge):
  E=self.E;pid=p['id'];groups=defaultdict(list)
  protected=set(ring(p['geometry']['boundary']))
  for f in self.feet.values():
   if f['part_id']==pid:protected.update(f['domain'][0])
  if pid=='B26.inner.1':
   for side,curve in bridge['boundary_curves'].items():
    for i,s in enumerate(curve['segments']):
     protected.update(self.coherent.protected_world_points if self.coherent else [vec(s['world_a']),vec(s['world_b'])]);E.emit('physical_edges',{'id':'bridge.'+side+'.%04d'%i,'class':'protected_interface','source':s,'retention_required':True,'reason':'A2048/B46 fixed18 side reference correspondences; actual retention independently checked later'})
  for c in cells:
   for role in ('upper','lower'):
    field=shifted(c['field'],Q(3)) if role=='upper' else c['field'];rids=[r.rsplit('.',1)[0]+'.upper' for r in c['references']] if role=='upper' else c['references']
    if role=='lower' and c['foot_id']:
     f=self.feet[c['foot_id']];aid=c['id']+'.attachment';E.reserve('events');self.attachments.append({'id':aid,'foot_id':f['id'],'part_id':pid,'poly':c['poly'],'reference_ids':rids+[f['id']+'.internal_attachment'],'field':f['upper'],'source_id':f['source_id'],'attachment_topology_id':f['id']+'.attachment_topology','exterior_face_id':None,'area':area(c['poly'])});E.emit('internal_attachments',self.attachments[-1]);continue
    groupfield=('common_region',c['candidate_region'],3 if role=='upper' else 0) if c['inside_bridge'] else field
    groups[(role,groupfield,c['highest_field'],None)].append((c,rids))
   if c['foot_id']:
    f=self.feet[c['foot_id']];groups[('foot_sole',f['sole'],c['highest_field'],f['id'])].append((c,[f['id']+'.sole']))
  regions=[]
  for gi,(key,members) in enumerate(sorted(groups.items(),key=lambda x:repr(x[0]))):
   role,field,hp,fid=key;loops=merge_rings([c['poly'] for c,r in members],E);regions.append({'id':pid+'.region.%05d'%gi,'role':role,'field':field,'foot':fid,'loops':loops,'members':members})
  # Physical region boundaries and junctions: classify from frozen field/support/interface, never from sizes.
  all_region_points=defaultdict(set)
  for g in regions:
   for loop in g['loops']:
    for v in loop:all_region_points[v].add(g['id'])
  protected.update(p for p,ids in all_region_points.items() if len(ids)>2)
  for g in regions:
   E.progress(pid+'.finite_regions');ts=self.region_triangles(g,protected);role=g['role'];layer='upper' if role=='upper' else ('sole:'+g['foot'] if role=='foot_sole' else 'lower');g['face_plan_indices']=[]
   # Only endpoint IDs on real field/support boundaries are physical; incidental collinear subdivisions may remain proof-only.
   for li,loop in enumerate(g['loops']):
    for i,(a,b) in enumerate(edges(loop)):E.emit('physical_edges',{'id':g['id']+'.loop.%04d.edge.%05d'%(li,i),'class':'protected_field_or_support_boundary','endpoints':[a,b],'field':g['field'],'part_id':pid,'reason':'boundary of maximal exact equal-field/support/interface region','retained_parameter_curve':True})
   for t in ts:
    keys=[(pid,layer,xy) for xy in t];rids=sorted({rid for c,rr in g['members'] for rid in rr})
    for xy,k in zip(t,keys):self.nominate(k,(xy[0],xy[1],self.candidate_height(g['field'],xy)),min(rids))
    if role!='upper':keys=[keys[0],keys[2],keys[1]]
    g['face_plan_indices'].append(len(self.plan));self.face(keys,role,pid,rids,t)
   E.emit('physical_regions',{'id':g['id'],'role':role,'field':g['field'],'loops':g['loops'],'triangles':ts,'members':[c['id'] for c,r in g['members']]})
  # Outer wall: use lower region boundary segments that lie on the approved outer outline.
  outline=ring(p['geometry']['boundary'])
  side_segments={}
  for c in cells:
   for a,b in edges(c['poly']):
    if any(between(a,u,v) and between(b,u,v) for u,v in edges(outline)):side_segments[(a,b)]=c
  # Coalesce only exactly collinear, same target-reference wall segments. Required corner endpoints remain.
  wall_groups=defaultdict(list)
  for (a,b),c in sorted(side_segments.items()):wall_groups[c['field']].append([a,b,list(c['references'])])
  for field,segments in sorted(wall_groups.items()):
   changed=True
   while changed:
    changed=False
    for i,s in enumerate(segments):
     hit=next((j for j,t in enumerate(segments) if i!=j and s[1]==t[0] and s[1] not in protected and between(s[1],s[0],t[1])),None)
     if hit is not None:
      t=segments[hit];segments[i]=[s[0],t[1],sorted(set(s[2]+t[2]))];segments.pop(hit);changed=True;break
   for a,b,rids in segments:self.add_wall(pid,a,b,field,Q(3),'lower','upper',rids,'side',protected)
  for f in self.feet.values():
   if f['part_id']!=pid:continue
   # Split foot perimeter at physical K boundary vertices, allowing same identity at the full attachment ring.
   available=[k[2] for k in self.proposals if k[0]==pid and k[1] in ('lower','sole:'+f['id'])]
   for a,b in edges(f['domain'][0]):
    pts=sorted(set([a,b]+[v for v in available if between(v,a,b)]),key=lambda v:dot(sub(v,a),sub(b,a)))
    for u,v in zip(pts,pts[1:]):self.add_wall(pid,u,v,f['sole'],Q(49,200),'sole:'+f['id'],'lower',[f['id']+'.sole',f['id']+'.internal_attachment'],'foot_side',protected)
  return regions
 def add_wall(self,pid,a,b,bottom,height_delta,lo,hi,rids,role,protected):
  # The ideal side reference is affine in (s,t) because target thickness is constant on this segment.
  xyz=[(a[0],a[1],height(bottom,a)),(b[0],b[1],height(bottom,b)),(b[0],b[1],height(bottom,b)+height_delta),(a[0],a[1],height(bottom,a)+height_delta)]
  keys=[(pid,lo,a),(pid,lo,b),(pid,hi,b),(pid,hi,a)]
  for k,v in zip(keys,xyz):self.nominate(k,v,min(rids))
  # Reversed relative to CCW XY domain: outward wall normal.
  for ids,uv in [([0,1,2],[(Q(0),Q(0)),(Q(1),Q(0)),(Q(1),Q(1))]),([0,2,3],[(Q(0),Q(0)),(Q(1),Q(1)),(Q(0),Q(1))])]:
   self.face([keys[i] for i in ids],role,pid,rids,{'uv':uv,'target_xyz':[xyz[i] for i in ids],'wall_segment':[a,b]})
 def finalize_vertices(self):
  E=self.E
  for key,choices in sorted(self.proposals.items(),key=lambda x:repr(x[0])):
   rid,v=self.choose_nomination(key,choices);v64=tuple(Q(float(x)) for x in v);v32=tuple(Q(b32(x)) for x in v64);idx=len(self.V);self.node[key]=idx
   d64=sum((a-b)**2 for a,b in zip(v64,v));d32=sum((a-b)**2 for a,b in zip(v32,v64));store=upper_sqrt(d64)+upper_sqrt(d32)
   rec={'id':'v.%06d'%idx,'key':key,'V_star':v,'V64_Q':v64,'V32_Q':v32,'V64_bits':[bithex(x,64) for x in v64],'V32_bits':[bithex(x,32) for x in v32],'E64_squared':d64,'E32_squared':d32,'simulated_storage_upper':store,'Eeval':None,'actual_total':'unverified','stored_bits':None,'evaluated_Q':None,'reopened_Q':None,'parent':None,'matrix_world':[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],'ideal_selected_reference':rid,'all_nomination_references':[a for a,b in choices]};self.V.append(rec);E.emit('finite_vertices',rec)
   E.check(store<=Q(1,12500),'REPRESENTATION_INFEASIBLE','vertex_storage_budget',rec)
  for i,f in enumerate(self.plan):
   ids=[self.node[k] for k in f['keys']];xyz=[self.V[j]['V32_Q'] for j in ids];star=[self.V[j]['V_star'] for j in ids]
   rec={k:v for k,v in f.items() if k!='keys'};rec.update(id='f.%06d'%i,vertex_ids=ids,star=star,simulated=xyz);self.faces.append(rec);E.emit('finite_faces',rec)
   E.check(cross3(sub(xyz[1],xyz[0]),sub(xyz[2],xyz[0]))!=(0,0,0),'REPRESENTATION_INFEASIBLE','stored_face_degenerate',rec)
   E.check(dot(cross3(sub(xyz[1],xyz[0]),sub(xyz[2],xyz[0])),cross3(sub(star[1],star[0]),sub(star[2],star[0])))>0,'REPRESENTATION_INFEASIBLE','stored_face_orientation',rec)
  E.completed.append('finite_storage')
 def mapping(self,regions):
  E=self.E
  for g in regions:
   for c,rids in g['members']:
    covered=Q(0)
    for fi in g['face_plan_indices']:
     face=self.faces[fi];xy=[p[:2] for p in face['star']];intersection=clip_triangle(c['poly'],xy)
     if len(intersection)<3 or area(intersection)==0:continue
     if area(intersection)<0:intersection.reverse()
     for q in triangles(intersection,E.check):
      E.reserve('mapping_records');E.reserve('proof_triangles');lambdas=[barycentric(p,xy) for p in q];uv=[(l[1],l[2]) for l in lambdas];signed=area(uv);expected_sign=1 if area(xy)>0 else -1
      E.check(signed*expected_sign>0 and all(all(x>=0 for x in l) and sum(l)==1 for l in lambdas),'PROOF_INCOMPLETE','mapping_positive_uv',{'domain':q,'uv':uv,'face':face['id']})
      mid='map.%06d'%len(self.maps);record={'id':mid,'atlas_cell_id':c['id'],'face_id':face['id'],'domain_vertices':q,'lambda_at_vertices':lambdas,'lambda_coefficients':[tuple(barycentric(p,xy)[j] for p in [(Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(1))]) for j in range(3)],'image_uv_vertices':uv,'image_area':abs(signed),'reference_ids':rids,'stage':'simulated'}
      # Convert values at origin/basis points to c0,c1,c2 affine coefficients.
      record['lambda_coefficients']=[(a,b-a,c0-a) for a,b,c0 in record['lambda_coefficients']]
      self.maps.append(record);E.emit('mappings',record);covered+=area(q)
      for rid in rids:
       ref=self.refs[rid];control=[]
       for p,lam in zip(q,lambdas):
        got=tuple(sum(lam[k]*face['star'][k][a] for k in range(3)) for a in range(3));target=(p[0],p[1],height(ref['field'],p));control.append(sub(got,target))
       self.bound(mid,rid,control,face['vertex_ids'])
    E.check(covered==area(c['poly']),'PROOF_INCOMPLETE','reference_domain_cover',{'cell':c['id'],'region':g['id'],'expected':area(c['poly']),'actual':covered})
  for f in self.faces:
   if f['role'] in ('side','foot_side'):
    controls=[sub(v,t) for v,t in zip(f['star'],f['parameter_triangle']['target_xyz'])];self.bound(f['id']+'.wall','wall_target',controls,f['vertex_ids'])
  E.completed.append('full_point_mappings_and_error')
 def bound(self,mid,rid,controls,ids):
  E=self.E;geom=upper_sqrt(max(dot(v,v) for v in controls));e64=max(upper_sqrt(self.V[j]['E64_squared']) for j in ids);e32=max(upper_sqrt(self.V[j]['E32_squared']) for j in ids);storage=e64+e32
  rec={'id':mid+'.'+rid,'mapping_id':mid,'reference_id':rid,'degree':1,'bernstein_multiindices':[[1,0,0],[0,1,0],[0,0,1]],'difference_coefficients':controls,'geom_upper':geom,'E64_upper':e64,'E32_upper':e32,'Eeval_upper':None,'simulated_storage_upper':storage,'simulated_total_upper':geom+storage,'actual_upper':None,'actual_status':'unverified','evaluated':'unverified','reopened':'unverified'};E.emit('error_bounds',rec)
  E.check(geom<=Q(1,50000) and storage<=Q(1,12500) and geom+storage<=Q(1,10000),'REPRESENTATION_INFEASIBLE','full_point_error_budget',rec)
 def internal_mapping(self):
  E=self.E
  for fid,f in sorted(self.feet.items()):
   boundary=f['domain'][0];points=[(k[2],i) for k,i in self.node.items() if k[0]==f['part_id'] and k[1]=='lower' and any(between(k[2],a,b) for a,b in edges(boundary))];lookup=dict(points);rr=[]
   for a,b in edges(boundary):rr.extend(sorted((p for p,i in points if p!=b and between(p,a,b)),key=lambda p:dot(sub(p,a),sub(b,a))))
   E.check(all(p in lookup for p in boundary),'PROOF_INCOMPLETE','internal_attachment_boundary_nodes_missing',{'foot':fid})
   ts=triangulate_region([rr],E,set(lookup));virtual=[]
   for i,t in enumerate(ts):
    E.reserve('proof_triangles');ids=[lookup[p] for p in t];xyz=[self.V[v]['V_star'] for v in ids];sim=[self.V[v]['V32_Q'] for v in ids]
    E.check(area([p[:2] for p in sim])>0,'REPRESENTATION_INFEASIBLE','internal_attachment_simulated_fold',{'foot':fid,'triangle':t,'simulated':sim});virtual.append((fid+'.interface.%04d'%i,t,ids,xyz));self.virtual.append({'id':virtual[-1][0],'foot_id':fid,'part_id':f['part_id'],'role':'foot_upper_attachment','star':xyz,'simulated':sim,'vertex_ids':ids});E.emit('attachment_triangles',{'id':virtual[-1][0],'foot_id':fid,'domain':t,'boundary_vertex_ids':ids,'ideal':xyz,'simulated':sim,'exterior_face_id':None})
   for a in [a for a in self.attachments if a['foot_id']==fid]:
    covered=Q(0)
    for tid,t,ids,xyz in virtual:
     poly=clip_triangle(a['poly'],t)
     if len(poly)<3 or area(poly)==0:continue
     if area(poly)<0:poly.reverse()
     for q in triangles(poly,E.check):
      E.reserve('mapping_records');E.reserve('proof_triangles');covered+=area(q);lam=[barycentric(p,t) for p in q];mid=a['id']+'.'+tid+'.%d'%self.E.counts['mapping_records'];E.emit('attachment_mappings',{'id':mid,'attachment_id':a['id'],'attachment_triangle_id':tid,'domain':q,'lambda_at_vertices':lam,'image_uv':[(l[1],l[2]) for l in lam],'attachment_topology_id':a['attachment_topology_id'],'exterior_face_id':None,'reference_ids':a['reference_ids']})
      for rid in a['reference_ids']:
       ref=self.refs[rid];controls=[]
       for p,l in zip(q,lam):
        got=tuple(sum(l[k]*xyz[k][ax] for k in range(3)) for ax in range(3));controls.append(sub(got,(p[0],p[1],height(ref['field'],p))))
       self.bound(mid,rid,controls,ids)
    E.check(covered==a['area'],'PROOF_INCOMPLETE','internal_attachment_full_positive_mapping',{'attachment':a['id'],'expected':a['area'],'actual':covered})
  E.completed.append('internal_attachment_mappings_and_error')
