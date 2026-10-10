"""Independent reference/edge/full-3D role checks against actual finite records."""
from collections import defaultdict
from exact_math import *
from atlas import centroid
from planar import side_point
from coherent_bridge import evaluate,normal,same_plane,sign

def field_from_vertices(t,xyz):return tuple(plane([(p[0],p[1],x[k]) for p,x in zip(t,xyz)]) for k in range(3))
def lift(field,p):return (p[0],p[1],height(field,p))

class BridgeChecker:
 def __init__(self,B,E,R=None,parts=None):self.B=B;self.E=E;self.R=R;self.parts=parts;self.role_counts=defaultdict(int);self.internal=[]
 def preflight(self):
  B=self.B;E=self.E;E.progress('independent_bridge_chart_partition')
  total=Q(0);originals=[{'id':s['id'],'uv':[vec(v) for v in s['local_tw']],'z':[Q(v[2]) for v in s['bottom_vertices']]} for s in B.original['surfaces']];nodal={}
  for p in B.patches:
   t=p['uv'];E.check(area(t)>0 and all(locate(v,B.R)>=0 for v in t),'PROOF_INCOMPLETE','CHECK_H_DOMAIN_ORIENTATION',{'patch':p['id']});total+=area(t)
   for u in t:
    if u not in nodal:
     original=[s for s in originals if locate(u,s['uv'])>=0];s=min(original,key=lambda x:x['id']);l=barycentric(u,s['uv']);nodal[u]=(s['id'],sum(a*b for a,b in zip(l,s['z'])))
    sid,chosen=nodal[u]
    E.check(chosen==height(p['h'],u),'PROOF_INCOMPLETE','CHECK_H_MIN_ORIGINAL_ID',{'patch':p['id'],'node':u,'source':sid,'expected':chosen})
   c=B.charts[p['P_id']]
   for u,x in zip(t,p['xy']):
    E.check(evaluate(c['inverse'],x)==u and height(p['W'],x)==height(p['h'],u),'PROOF_INCOMPLETE','CHECK_P_h_W_CORRESPONDENCE',{'patch':p['id']})
  E.check(total==area(B.R),'PROOF_INCOMPLETE','CHECK_H_FULL_AREA',{'total':total,'expected':area(B.R)})
  boxes={p['id']:bbox(p['uv']) for p in B.patches}
  def leaf(i,j):
   a,b=B.patches[i],B.patches[j];q=clip_triangle(a['uv'],b['uv']);E.check(len(q)<3 or area(q)==0,'PROOF_INCOMPLETE','CHECK_H_POSITIVE_OVERLAP',{'patches':[i,j],'domain':q})
   for u in q:E.check(height(a['h'],u)==height(b['h'],u),'PROOF_INCOMPLETE','CHECK_H_TRACE_CONTINUITY',{'patches':[i,j],'point':u})
   return {'intersection':q,'trace_equal':True}
  pair_tree(list(boxes),list(boxes),boxes,boxes,lambda r:E.emit('independent_h_partition_pairs',r),leaf,E.reserve,'h_partition',True)
  old=[([vec(v[:2]) for v in s['bottom_vertices']],s['id']) for s in B.original['surfaces']]
  for patch in B.patches:
   missing=[patch['xy']]
   covers0=[xy for xy,sid in old if separated(patch['box'],bbox(xy)) is None]+[q['domain'] for q in B.completions if separated(patch['box'],bbox(q['domain'])) is None]
   for cover in covers0:
    remaining=[]
    for pp in missing:
     E.reserve('pair_leaves_Q_verification');pieces=convex_subtract(pp,cover);E.reserve('events',len(pieces));remaining.extend(pieces)
    missing=remaining
    if not missing:break
   E.check(not missing,'PROOF_INCOMPLETE','CHECK_WORLD_L_OLD_PLUS_Q_INCOMPLETE',{'patch':patch['id'],'missing':missing})
  for q in B.completions:
   E.check(all(locate(p,B.L)>=0 for p in q['domain']),'PROOF_INCOMPLETE','CHECK_Q_OUTSIDE_L',{'id':q['id']})
   for xy,sid in old:
    if separated(bbox(q['domain']),bbox(xy)) is not None:continue
    E.reserve('pair_leaves_Q_verification');overlap=clip_triangle(q['domain'],xy);E.check(len(overlap)<3 or area(overlap)==0,'PROOF_INCOMPLETE','CHECK_Q_ALREADY_COVERED',{'id':q['id'],'original':sid,'overlap':overlap})
   E.emit('independent_Q_certificate',{'id':q['id'],'old_positive_overlap':False,'inside_L':True,'boundary_membership_separate':True})
  originals_by_id={s['id']:{'uv':[vec(v) for v in s['local_tw']],'field':field_from_vertices([vec(v) for v in s['local_tw']],[vec(v) for v in s['bottom_vertices']])} for s in B.original['surfaces']}
  original_segments=[edge for s in originals_by_id.values() for edge in edges(s['uv'])]+list(edges(B.R))
  for er in B.edge_records:
   a,b=er['uv'];lp=side_point(a,b,original_segments,True);rp=side_point(a,b,original_segments,False);left=sorted(i for i,s in originals_by_id.items() if locate(lp,s['uv'])>=0);right=sorted(i for i,s in originals_by_id.items() if locate(rp,s['uv'])>=0)
   E.check(left==er['left_reference_ids'] and right==er['right_reference_ids'],'PROOF_INCOMPLETE','CHECK_ORIGINAL_EDGE_SIDE_LABELS',{'edge':er['id'],'expected_left':left,'expected_right':right,'recorded_left':er['left_reference_ids'],'recorded_right':er['right_reference_ids']})
   fold=any(not same_plane(normal(originals_by_id[i]['field']),normal(originals_by_id[j]['field'])) for i in left for j in right);expected='protected_identity_interface' if not left or not right else ('protected_fold' if fold else 'diagnostic_same_field');E.check(expected==er['original_class'],'PROOF_INCOMPLETE','CHECK_ORIGINAL_EDGE_CLASSIFICATION',{'edge':er['id'],'expected':expected})
   for pair in er['original_one_sided']:
    E.check(pair['left_field']==originals_by_id[pair['left_id']]['field'] and pair['right_field']==originals_by_id[pair['right_id']]['field'],'PROOF_INCOMPLETE','CHECK_ORIGINAL_EDGE_FIELDS',{'edge':er['id']})
   E.emit('independent_original_edge_semantics',{'id':er['id'],'left':left,'right':right,'expected_class':expected,'side_probe_rule':'exact open halfedge side with half minimum positive intersection with all original support lines','derived_from_original_inputs_not_K':True})
  E.completed.append('independent_R_P_h_W_partition')
 def bind(self,R,parts):self.R=R;self.parts=parts
 def surface_faces(self,role):
  if role=='upper':return [f for f in self.R.faces if f['part_id']=='B26.inner.1' and f['role']=='upper']
  return [f for f in self.R.faces if f['part_id']=='B26.inner.1' and f['role']=='lower']+[f for f in self.R.virtual if f['part_id']=='B26.inner.1']
 def error(self,role,rid,domain,S,G,face,lams,extra=None):
  E=self.E;R=self.R;E.reserve('mapping_records');E.reserve('proof_triangles');E.check(all(all(w>=0 for w in l) and sum(l)==1 for l in lams),'PROOF_INCOMPLETE','ROLE_NONCONVEX_BASIS',{'role':role,'reference':rid,'weights':lams});E.check(len(lams)!=3 or area([(l[1],l[2]) for l in lams])!=0,'PROOF_INCOMPLETE','ROLE_ZERO_PARAMETER_IMAGE',{'role':role,'reference':rid,'weights':lams});mid='fullrole.%06d'%E.counts['mapping_records'];ids=face['vertex_ids'];ks=[tuple(sum(l[k]*face['star'][k][a] for k in range(3)) for a in range(3)) for l in lams];sim=[tuple(sum(l[k]*face['simulated'][k][a] for k in range(3)) for a in range(3)) for l in lams];d=[sub(a,b) for a,b in zip(ks,S)];R.bound(mid,rid,d,ids)
  self.role_counts[role]+=1
  E.emit('role_mapping',{'id':mid,'surface_role':role,'derived_from':rid,'reference_parameter_domain':domain,'reference_S':S,'candidate_G':G,'K_star_mapping':ks,'K_sim_mapping':sim,'actual_storage_basis_ids':ids,'weights':lams,'whole_domain_partition_piece':domain,'whole_boundary':list(edges(domain)) if len(domain)>2 else domain,'geometry_error_id':mid+'.'+rid,'exterior_or_internal':'internal' if face in R.virtual or face.get('internal') else 'exterior','extra':extra})
  E.emit('geometry_error',{'id':mid+'.'+rid,'role_id':mid,'S_values':S,'G_values':G,'K_star_values':ks,'G_minus_S':[sub(a,b) for a,b in zip(G,S)],'K_star_minus_G':[sub(a,b) for a,b in zip(ks,G)],'bernstein_vectors_Kstar_minus_S':d,'exact_norm_bound':upper_sqrt(max(dot(x,x) for x in d)),'same_cumulative_budget':True,'all_XYZ':True})
  return ks,sim
 def original_references(self):
  E=self.E;B=self.B;E.progress('full_old_1840_parameter_reference_mapping')
  for s in B.surfaces:
   for role,off in [('lower',Q(0)),('upper',Q(3))]:
    covered=Q(0);fragments=[]
    for patch in B.patches:
     if separated(s['box'],bbox(patch['uv'])) is not None:continue
     q=clip_triangle(s['uv'],patch['uv'])
     if len(q)<3 or area(q)==0:continue
     if area(q)<0:q.reverse()
     chart=B.charts[patch['P_id']];world=[evaluate(chart['field'],u) for u in q]
     for f in self.surface_faces(role):
      E.tick();fxy=[v[:2] for v in f['star']]
      if separated(bbox(world),bbox(fxy)) is not None:continue
      E.reserve('pair_leaves_old_reference');hit=clip_triangle(world,fxy)
      if len(hit)<3 or area(hit)==0:continue
      if area(hit)<0:hit.reverse()
      for xy in triangles(hit,E.check):
       uv=[evaluate(chart['inverse'],x) for x in xy];covered+=area(uv);fragments.append(uv);S=[add(evaluate(s['field'],u),(Q(0),Q(0),off)) for u in uv];G=[(x[0],x[1],height(patch['W'],x)+off) for x in xy];lam=[barycentric(x,fxy) for x in xy]
       self.error('original_bridge_'+role,'bridge.orig.%d.%s'%(s['id'],role),uv,S,G,f,lam,{'original_surface_id':s['id'],'P_chart_id':chart['id'],'h_patch':patch['id'],'includes_original_T_outside_L':True})
    E.check(covered==abs(area(s['uv'])),'PROOF_INCOMPLETE','OLD_REFERENCE_FULL_U_UNCOVERED',{'id':s['id'],'role':role,'expected':abs(area(s['uv'])),'actual':covered})
    self.partition(fragments,s['uv'],'original_U.%d.%s'%(s['id'],role))
  E.completed.append('full_original_bridge_XYZ_mapping')
 def partition(self,pieces,domain,tag):
  E=self.E;boxes={i:bbox(t) for i,t in enumerate(pieces)}
  E.check(sum(abs(area(p)) for p in pieces)==abs(area(domain)),'PROOF_INCOMPLETE','ROLE_PARTITION_AREA',{'tag':tag})
  for p in pieces:E.check(all(locate(v,domain)>=0 for v in p),'PROOF_INCOMPLETE','ROLE_PARTITION_OUTSIDE',{'tag':tag,'piece':p})
  def leaf(i,j):
   p=clip_triangle(pieces[i],pieces[j]);E.check(len(p)<3 or area(p)==0,'PROOF_INCOMPLETE','ROLE_PARTITION_OVERLAP',{'tag':tag,'intersection':p});return {'intersection':p}
  pair_tree(list(boxes),list(boxes),boxes,boxes,lambda r:E.emit('role_partition_pairs',dict(r,role=tag)),leaf,E.reserve,'role_partition',True)
 def completions(self):
  E=self.E;B=self.B;E.progress('all_completion_Q_lower_upper_mapping')
  for q in B.completions:
   for role,off in [('lower',Q(0)),('upper',Q(3))]:
    covered=Q(0);pieces=[]
    for f in self.surface_faces(role):
     xy=[v[:2] for v in f['star']]
     if separated(bbox(q['domain']),bbox(xy)) is not None:continue
     E.reserve('pair_leaves_completion_mapping');hit=clip_triangle(q['domain'],xy)
     if len(hit)<3 or area(hit)==0:continue
     if area(hit)<0:hit.reverse()
     for t in triangles(hit,E.check):
      covered+=area(t);pieces.append(t);S=[(p[0],p[1],height(q['lower_W'],p)+off) for p in t];self.error('completion_bridge_'+role,q['id']+'.'+role,t,S,S,f,[barycentric(p,xy) for p in t])
    E.check(covered==abs(area(q['domain'])),'PROOF_INCOMPLETE','COMPLETION_FULL_DOMAIN_MISSING',{'id':q['id'],'role':role});self.partition(pieces,q['domain'],q['id']+'.'+role)
  E.completed.append('all_Q_lower_upper_mapping')
 def incidence(self):
  inc=defaultdict(list)
  for f in self.R.faces:
   for a,b in edges(f['vertex_ids']):inc[tuple(sorted((a,b)))].append(f)
  return inc
 def chain(self,a,b,layer,tag):
  R=self.R;E=self.E;inc=self.incidence();d=sub(b,a);axis=next(k for k in range(2) if d[k]);out=[]
  for (i,j),faces in inc.items():
   vi,vj=R.V[i],R.V[j]
   if vi['key'][:2]!=('B26.inner.1',layer) or vj['key'][:2]!=('B26.inner.1',layer):continue
   u,v=vi['V_star'][:2],vj['V_star'][:2]
   if u!=v and between(u,a,b) and between(v,a,b):
    x,y=(u[axis]-a[axis])/d[axis],(v[axis]-a[axis])/d[axis]
    if x>y:x,y,i,j=y,x,j,i
    out.append((x,y,i,j))
  out.sort();cursor=Q(0)
  for x,y,i,j in out:E.check(x==cursor and y>x,'PROOF_INCOMPLETE','PROTECTED_CHAIN_GAP_OVERLAP',{'id':tag,'layer':layer,'chain':out,'cursor':cursor});cursor=y
  E.check(cursor==1,'PROOF_INCOMPLETE','PROTECTED_FINITE_CHAIN_MISSING',{'id':tag,'layer':layer,'world':[a,b],'chain':out})
  return out
 def field_on_side(self,f,edge):
  t=f['star'];n=cross3(sub(t[1],t[0]),sub(t[2],t[0]));sim=f['simulated'];ns=cross3(sub(sim[1],sim[0]),sub(sim[2],sim[0]));a,b=edge
  other=next(p for p in t if p[:2] not in (a,b));side=sign(cross(sub(b,a),sub(other[:2],a)))
  # Normalize lower-face orientation to increasing XY parameter for original comparisons.
  if n[2]<0:n=mul(n,Q(-1));ns=mul(ns,Q(-1))
  return {'face_id':f['id'],'star_vertices':t,'simulated_vertices':sim,'K_star_normal':n,'K_sim_normal':ns,'side':side}
 def edge_classification(self):
  E=self.E;B=self.B;R=self.R;E.progress('all_original_G_K_one_sided_edges');inc=self.incidence()
  for er in B.edge_records:
   if not er['original_class'].startswith('protected'):continue
   a,b=er['world']
   for role in ('lower','upper'):
    chain=self.chain(a,b,role,er['id'])
    for x,y,i,j in chain:
     e=tuple(sorted((i,j)));horizontal=[f for f in inc[e] if f['role']==role];fields=[self.field_on_side(f,[R.V[i]['V_star'][:2],R.V[j]['V_star'][:2]]) for f in horizontal]
     uv0,uv1=er['uv'];u=add(uv0,mul(sub(uv1,uv0),(x+y)/2));G=[]
     for patch in B.patches:
      if locate(u,patch['uv'])>=0:G.append({'patch_id':patch['id'],'field':patch['W'],'normal':(-patch['W'][0],-patch['W'][1],Q(1))})
     rec=dict(er,role=role,actual_finite_edge_ids=[i,j],actual_finite_chain=chain,K_fields=fields,G_fields=G,shared_storage_ids=[i,j]);E.emit('edge_classification_v2',rec)
     if er['original_class']=='protected_fold':
      E.check(len(fields)==2,'PROOF_INCOMPLETE','PROTECTED_FOLD_TWO_SIDES_MISSING',rec);left=next((f for f in fields if f['side']>0),None);right=next((f for f in fields if f['side']<0),None)
      E.check(left is not None and right is not None,'PROOF_INCOMPLETE','PROTECTED_FOLD_SIDE_ORIENTATION',rec)
      E.check(not same_plane(left['K_star_normal'],right['K_star_normal']) and not same_plane(left['K_sim_normal'],right['K_sim_normal']),'REPRESENTATION_INFEASIBLE','PROTECTED_FOLD_FLATTENED',rec)
      tau=sub(R.V[j]['V_star'],R.V[i]['V_star']);sgn=sign(dot(tau,cross3(left['K_star_normal'],right['K_star_normal'])));E.check(sgn==er['original_bend_sign'],'REPRESENTATION_INFEASIBLE','PROTECTED_FOLD_SIGN_CHANGED',rec)
  # Every new finite edge is checked, not only the P diagonal. Original protected
  # subedges may cover an edge in several intervals; a mixed edge is rejected.
  for (i,j),fs in inc.items():
   if len(fs)!=2 or fs[0]['part_id']!='B26.inner.1' or fs[0]['role']!=fs[1]['role'] or fs[0]['role'] not in ('lower','upper'):continue
   a,b=R.V[i]['V_star'][:2],R.V[j]['V_star'][:2];m=mul(add(a,b),Q(1,2))
   if locate(m,B.L)<0:continue
   protected=[r for r in B.edge_records if r['original_class']=='protected_fold' and between(a,*r['world']) and between(b,*r['world'])]
   fields=[self.field_on_side(f,[a,b]) for f in fs]
   if protected:continue
   coplanar=same_plane(fields[0]['K_star_normal'],fields[1]['K_star_normal']);stored_coplanar=same_plane(fields[0]['K_sim_normal'],fields[1]['K_sim_normal'])
   rec={'id':'newedge.%d.%d'%(i,j),'role':fs[0]['role'],'world':[a,b],'actual_finite_edge_ids':[i,j],'K_fields':fields,'classification':'diagnostic_chart_line' if coplanar and stored_coplanar else ('storage_only_tangent_change' if coplanar else 'candidate_only_tangent_discontinuity'),'shared_storage':True,'ideal_coplanar':coplanar}
   E.emit('edge_classification_v2',rec);E.check(coplanar,'REPRESENTATION_INFEASIBLE','UNAPPROVED_RIDGE_REQUIRED',rec)
  E.completed.append('all_actual_protected_and_new_edge_classification')
 def interpolate_chain(self,chain,s,sim=False):
  R=self.R
  c=next(c for c in chain if c[0]<=s<=c[1]);x,y,i,j=c;q=(s-x)/(y-x);key='V32_Q' if sim else 'V_star';p=add(mul(R.V[i][key],1-q),mul(R.V[j][key],q));return p,{i:1-q,j:q}
 def side_roles(self):
  E=self.E;R=self.R;B=self.B;outline=ring(next(p for p in self.parts if p['id']=='B26.inner.1')['geometry']['boundary']);E.progress('18_sides_full_curves_vertical_interfaces')
  for seg in B.side_segments:
   a,b=[B.P(u) for u in seg['uv']];lo=self.chain(a,b,'lower',seg['id']);hi=self.chain(a,b,'upper',seg['id']);knots={Q(0),Q(1)}
   for c in lo+hi:knots.update(c[:2])
   for patch in B.patches:
    for u,v in edges(patch['xy']):
     for p in intersections(a,b,u,v):
      ax=next(k for k in range(2) if a[k]!=b[k]);knots.add((p[ax]-a[ax])/(b[ax]-a[ax]))
   # Original plate boundaries also split the full interface error domain.
   plate_refs=[r for r in R.refs.values() if r['part_id']=='B26.inner.1' and r['kind'] in ('plate_declared','gap_extension') and r['surface_role']=='lower']
   for ref in plate_refs:
    for rr in ref['domain']:
     for u,v in edges(rr):
      for p in intersections(a,b,u,v):
       ax=next(k for k in range(2) if a[k]!=b[k]);knots.add((p[ax]-a[ax])/(b[ax]-a[ax]))
   for u,v in edges(outline):
    for p in intersections(a,b,u,v):
     ax=next(k for k in range(2) if a[k]!=b[k]);knots.add((p[ax]-a[ax])/(b[ax]-a[ax]))
   for s0,s1 in zip(sorted(knots),sorted(knots)[1:]):
    coords=[add(a,mul(sub(b,a),s)) for s in (s0,s1)];m=mul(add(coords[0],coords[1]),Q(1,2));location=locate(m,outline);E.check(location>=0,'PROOF_INCOMPLETE','BRIDGE_INTERFACE_OUTSIDE_PLATE',{'segment':seg['id'],'interval':[s0,s1]});internal=location==1
    lows=[self.interpolate_chain(lo,s) for s in (s0,s1)];ups=[self.interpolate_chain(hi,s) for s in (s0,s1)]
    for lower,upper in zip(lows,ups):E.check(sub(upper[0],lower[0])==(0,0,3),'REPRESENTATION_INFEASIBLE','IDEAL_SIDE_THICKNESS_NOT_3',{'segment':seg['id'],'lower':lower,'upper':upper})
    for role,off,values in [('side_lower_curve',Q(0),lows),('side_upper_curve',Q(3),ups)]:
     ids=sorted({i for p,w in values for i in w});controls=[];stored=[];original=[];G=[];star=[]
     for s,(p,weights),xy in zip((s0,s1),values,coords):
      target=add(add(seg['original_xyz'][0],mul(sub(seg['original_xyz'][1],seg['original_xyz'][0]),s)),(0,0,off));original.append(target);G.append((xy[0],xy[1],B.W(xy)+off));star.append(p);controls.append(sub(p,target));stored.append(tuple(sum(w*R.V[i]['V32_Q'][k] for i,w in weights.items()) for k in range(3)))
     R.bound(seg['id']+'.'+role+'.'+str(s0),seg['id'],controls,ids);self.role_counts[role]+=1;E.emit('role_mapping',{'surface_role':role,'derived_from':seg['id'],'full_interval_piece':[s0,s1],'reference_S':original,'candidate_G':G,'K_star_mapping':star,'K_sim_mapping':stored,'actual_storage_basis_ids':ids,'weights':[w for p,w in values],'closed_endpoints_both_kept':True})
    samples=[lows[0],lows[1],ups[1],ups[0]];uv=[(s0,Q(0)),(s1,Q(0)),(s1,Q(1)),(s0,Q(1))]
    for inds in [(0,1,2),(0,2,3)]:
     ids=sorted({i for k in inds for i in samples[k][1]});xyz=[samples[k][0] for k in inds];sim=[tuple(sum(w*R.V[i]['V32_Q'][ax] for i,w in samples[k][1].items()) for ax in range(3)) for k in inds];target=[add(add(seg['original_xyz'][0],mul(sub(seg['original_xyz'][1],seg['original_xyz'][0]),uv[k][0])),(0,0,3*uv[k][1])) for k in inds];gs=[(add(a,mul(sub(b,a),uv[k][0]))[0],add(a,mul(sub(b,a),uv[k][0]))[1],B.W(add(a,mul(sub(b,a),uv[k][0])))+3*uv[k][1]) for k in inds];controls=[sub(x,y) for x,y in zip(xyz,target)]
     rid=seg['id']+'.vertical.'+str(s0)+'.'+str(inds);R.bound(rid,seg['id'],controls,ids);self.role_counts['bridge_vertical_band']+=1;record={'id':rid,'surface_role':'bridge_vertical_band','derived_from':seg['id'],'domain':[uv[k] for k in inds],'reference_S':target,'candidate_G':gs,'K_star_mapping':xyz,'K_sim_mapping':sim,'actual_storage_basis_ids':ids,'weights':[samples[k][1] for k in inds],'exterior_or_internal':'internal' if internal else 'exterior','frozen_adjacency':{'original_outline':outline,'segment_location':location},'thickness_ideal':3};E.emit('role_mapping',record)
     # Every plate field touching this interface retains its own full XYZ reference.
     applicable=[r for r in plate_refs if covers(m,r['domain'])]
     E.check(not internal or bool(applicable),'PROOF_INCOMPLETE','BRIDGE_PLATE_INTERFACE_REFERENCE_UNDEFINED',{'segment':seg['id'],'interval':[s0,s1]})
     for ref in applicable:
      S=[(xy[0],xy[1],height(ref['field'],xy)+3*uv[k][1]) for k in inds for xy in [add(a,mul(sub(b,a),uv[k][0]))]];R.bound(rid,ref['id'],[sub(x,y) for x,y in zip(xyz,S)],ids);E.emit('bridge_plate_original_interface_errors',{'id':rid+'.'+ref['id'],'original_reference_id':ref['id'],'reference_S':S,'K_star_mapping':xyz,'domain':[uv[k] for k in inds]})
     if not internal:self.exterior_band_support(record,xyz,sim)
     if internal:self.internal.append({'id':rid,'part_id':'B26.inner.1','star':xyz,'simulated':sim,'role':'internal_bridge_plate','whole_boundary':[samples[k][0] for k in (0,1,2,3)],'actual_storage_basis_ids':ids,'weights':[samples[k][1] for k in inds]});self.role_counts['internal_bridge_plate']+=1
    E.emit('thickness_pair',{'id':seg['id']+'.'+str(s0),'paired_domain':[s0,s1],'nominal_vector':[0,0,3],'ideal_vectors':[sub(u[0],l[0]) for l,u in zip(lows,ups)],'actual_vectors':[sub(self.interpolate_chain(hi,s,True)[0],self.interpolate_chain(lo,s,True)[0]) for s in (s0,s1)],'independent_thickness_budget':None})
  E.completed.append('full_18_side_and_bridge_plate_roles')
 def auxiliary_curves(self):
  E=self.E;B=self.B;R=self.R;inc=defaultdict(list)
  for patch in B.patches:
   for a,b in edges(patch['uv']):inc[tuple(sorted((a,b)))].append(patch)
  for (u,v),patches in inc.items():
   if len(patches)!=2:continue
   a,b=B.P(u),B.P(v);protected=[r for r in B.edge_records if r['original_class']=='protected_fold' and between(u,*r['uv']) and between(v,*r['uv'])]
   if protected:continue
   gn=[(-p['W'][0],-p['W'][1],Q(1)) for p in patches];g_same=same_plane(*gn)
   for role in ('lower','upper'):
    fs=self.surface_faces(role);knots={Q(0),Q(1)};axis=next(k for k in range(2) if a[k]!=b[k])
    for f in fs:
     for x,y in edges([z[:2] for z in f['star']]):
      for p in intersections(a,b,x,y):knots.add((p[axis]-a[axis])/(b[axis]-a[axis]))
    for t0,t1 in zip(sorted(knots),sorted(knots)[1:]):
     mid=add(a,mul(sub(b,a),(t0+t1)/2));owners=[f for f in fs if locate(mid,[p[:2] for p in f['star']])>=0];E.check(bool(owners),'PROOF_INCOMPLETE','AUXILIARY_CURVE_IMAGE_MISSING',{'uv':[u,v],'role':role,'interval':[t0,t1]});fields=[field_from_vertices([p[:2] for p in f['star']],f['star']) for f in owners];normals=[normal(f) for f in fields];same=all(same_plane(normals[0],n) for n in normals)
     rec={'id':'aux.%d'%E.counts['edge_segments'],'role':role,'uv':[u,v],'world':[a,b],'interval':[t0,t1],'G_one_sided_fields':[p['W'] for p in patches],'G_one_sided_normals':gn,'K_star_one_sided_fields':fields,'actual_face_ids':[f['id'] for f in owners],'classification':'diagnostic_chart_line' if g_same else 'candidate_only_tangent_discontinuity','ideal_new_ridge_removed':same,'original_protected_identity':None};E.reserve('edge_segments');E.emit('edge_classification_v2',rec);E.check(same,'REPRESENTATION_INFEASIBLE','UNAPPROVED_RIDGE_REQUIRED',rec)
  E.completed.append('all_G_auxiliary_curves_no_new_ridge')
 def nonbridge_roles(self):
  E=self.E;R=self.R;E.progress('full_plate_foot_role_ledger')
  byface={f['id']:f for f in R.faces}
  for m in R.maps:
   f=byface[m['face_id']]
   for rid in m['reference_ids']:
    ref=R.refs[rid]
    if ref['kind'] in ('bridge','bridge_common'):continue
    role='foot_sole' if ref['kind']=='foot_sole' else 'original_plate_'+ref['surface_role'];domain=m['domain_vertices'];S=[lift(ref['field'],p) for p in domain];G=[lift(ref['field'],p) for p in domain];self.error(role,rid,domain,S,G,f,m['lambda_at_vertices'])
  for f in R.faces:
   if f['role'] not in ('side','foot_side'):continue
   role='foot_wall' if f['role']=='foot_side' else 'plate_exterior_vertical';target=f['parameter_triangle']['target_xyz'];self.error(role,f['id']+'.original_wall',f['parameter_triangle']['uv'],target,target,f,[(Q(1),Q(0),Q(0)),(Q(0),Q(1),Q(0)),(Q(0),Q(0),Q(1))])
  for f in R.virtual:
   foot=R.feet[f['foot_id']];xy=[p[:2] for p in f['star']];S=[lift(foot['upper'],p) for p in xy];identity=[(Q(1),Q(0),Q(0)),(Q(0),Q(1),Q(0)),(Q(0),Q(0),Q(1))];self.error('foot_upper_attachment',foot['id'],xy,S,S,f,identity);self.error('plate_foot_attachment',foot['id'],xy,S,S,f,identity)
   # Existing attachment mappings retain every overlapping original plate reference;
   # the independent original coverage checker checks their entire positive area.
   self.internal.append(dict(f,role='plate_foot_attachment'))
  E.completed.append('all_plate_and_foot_role_ledger')
 def thickness(self):
  E=self.E;R=self.R;E.progress('full_paired_ideal_and_simulated_thickness')
  for part in self.parts:
   pid=part['id'];upper=[f for f in R.faces if f['part_id']==pid and f['role']=='upper'];lower=[f for f in R.faces if f['part_id']==pid and f['role']=='lower']+[f for f in R.virtual if f['part_id']==pid]
   self.paired_faces(upper,lower,Q(3),'plate.'+pid)
  for fid,foot in R.feet.items():
   upper=[f for f in R.virtual if f['foot_id']==fid];lower=[f for f in R.faces if f['role']=='foot_sole' and fid+'.sole' in f['references']];self.paired_faces(upper,lower,Q(49,200),'foot.'+fid)
  E.completed.append('full_3m_and_foot_thickness_pairs')
 def paired_faces(self,upper,lower,thickness,tag):
  E=self.E
  for a in upper:
   axy=[p[:2] for p in a['star']];pieces=[]
   for b in lower:
    bxy=[p[:2] for p in b['star']]
    if separated(bbox(axy),bbox(bxy)) is not None:continue
    E.reserve('pair_leaves_thickness');q=clip_triangle(axy,bxy)
    if len(q)<3 or area(q)==0:continue
    if area(q)<0:q.reverse()
    pieces.append(q);actual=[]
    for p in q:
     la,lb=barycentric(p,axy),barycentric(p,bxy);ideal=[];sim=[]
     for k in range(3):ideal.append(sum(la[i]*a['star'][i][k]-lb[i]*b['star'][i][k] for i in range(3)));sim.append(sum(la[i]*a['simulated'][i][k]-lb[i]*b['simulated'][i][k] for i in range(3)))
     E.check(tuple(ideal)==(0,0,thickness),'REPRESENTATION_INFEASIBLE','IDEAL_FULL_THICKNESS_RELATION',{'tag':tag,'upper':a['id'],'lower':b['id'],'point':p,'difference':ideal});actual.append(sim)
    E.emit('thickness_pair',{'id':tag+'.'+a['id']+'.'+b['id'],'domain':q,'upper_id':a['id'],'lower_id':b['id'],'nominal_vector':[0,0,thickness],'ideal_identity':True,'actual_difference_vectors':actual,'actual_residuals':[sub(tuple(x),(0,0,thickness)) for x in actual],'actual_exact_nominal':all(tuple(x)==(0,0,thickness) for x in actual),'separate_tolerance':None})
   self.partition(pieces,axy,'thickness.'+a['id'])
 def point_inside(self,p,pid):
  E=self.E;direction=(Q(1),Q(17),Q(101));crossings=[]
  for f in self.R.faces:
   if f['part_id']!=pid:continue
   E.reserve('pair_leaves_internal_ray');t=f['simulated'];n=cross3(sub(t[1],t[0]),sub(t[2],t[0]));den=dot(n,direction)
   if den==0:continue
   u=dot(n,sub(t[0],p))/den
   if u<=0:continue
   x=add(p,mul(direction,u));axis=max(range(3),key=lambda k:abs(n[k]));pr=lambda v:tuple(v[k] for k in range(3) if k!=axis);loc=locate(pr(x),[pr(v) for v in t]);E.check(loc!=0,'PROOF_INCOMPLETE','INTERNAL_FIXED_RAY_DEGENERACY',{'point':p,'face':f['id']})
   if loc==1:crossings.append({'face':f['id'],'parameter':u})
  E.check(len(crossings)%2==1,'REPRESENTATION_INFEASIBLE','INTERNAL_DOMAIN_OUTSIDE_VOLUME',{'point':p,'part':pid,'crossings':crossings});return crossings
 def internal_volume(self):
  E=self.E;R=self.R;E.progress('full_internal_positive_domain_volume')
  for a in self.internal:
   xyz=a['simulated'];n=cross3(sub(xyz[1],xyz[0]),sub(xyz[2],xyz[0]));E.check(n!=(0,0,0),'REPRESENTATION_INFEASIBLE','INTERNAL_TRIANGLE_COLLAPSED',{'id':a['id']})
   # Whole interface boundaries in actual storage coordinates, never invented nodes.
   if a.get('foot_id'):
    f=R.feet[a['foot_id']];rr=f['domain'][0];ordered=[]
    for u,v in edges(rr):
     matches=[(k[2],i) for k,i in R.node.items() if k[:2]==(f['part_id'],'lower') and k[2]!=v and between(k[2],u,v)];matches.sort(key=lambda z:dot(sub(z[0],u),sub(v,u)));ordered.extend(R.V[i]['V32_Q'] for p,i in matches)
    boundary=list(edges(ordered))
   else:
    # Each band's actual top/bottom/per-end boundary from the same stored basis.
    weights=a['weights'];allids=a['actual_storage_basis_ids'];boundary=[]
    # Any permitted shell contact must lie on a real incident shell edge with
    # endpoints in this band's storage basis, rather than a guessed ideal curve.
    for f in R.faces:
     if f['part_id']==a['part_id']:
      for i,j in edges(f['vertex_ids']):
       if i in allids and j in allids:boundary.append((R.V[i]['V32_Q'],R.V[j]['V32_Q']))
   def on_boundary(p):
    return any(cross3(sub(p,u),sub(v,u))==(0,0,0) and all(min(x,y)<=z<=max(x,y) for z,x,y in zip(p,u,v)) for u,v in boundary)
   for f in R.faces:
    if separated(bbox(xyz),bbox(f['simulated'])) is not None:continue
    E.reserve('pair_leaves_internal_shell');hit=triangle_intersection(xyz,f['simulated'])
    if not hit:continue
    axis=max(range(3),key=lambda k:abs(n[k]));pr=lambda v:tuple(v[k] for k in range(3) if k!=axis)
    if len(hit)>=3:
     noncollinear=any(cross(sub(pr(hit[i]),pr(hit[0])),sub(pr(hit[j]),pr(hit[0])))!=0 for i in range(1,len(hit)) for j in range(i+1,len(hit)))
     E.check(not noncollinear,'REPRESENTATION_INFEASIBLE','DUPLICATE_INTERNAL_EXTERIOR_AREA',{'internal':a['id'],'face':f['id'],'intersection':hit})
    E.check(all(on_boundary(p) for p in hit),'REPRESENTATION_INFEASIBLE','INTERNAL_SHELL_CROSSING',{'internal':a['id'],'face':f['id'],'intersection':hit})
   m=mul(tuple(sum(p[k] for p in xyz) for k in range(3)),Q(1,3));crossings=self.point_inside(m,a['part_id']);E.emit('volume_side_occupancy',{'id':a['id'],'surface_role':a['role'],'actual_storage_basis_ids':a.get('actual_storage_basis_ids',a.get('vertex_ids')),'weights':a.get('weights','identity_boundary_vertices'),'simulated_triangle':xyz,'whole_boundary':boundary,'centroid':m,'inside_crossings':crossings,'proof':'nondegenerate connected triangle interior, no shell contact except approved boundary, interior sample strictly inside a closed component; hence entire open interface inside, with volume on both sides','no_exterior_face_created':True})
  E.completed.append('all_internal_full_domain_volume_occupancy')
 def finish(self):
  required={'original_bridge_lower','original_bridge_upper','side_lower_curve','side_upper_curve','bridge_vertical_band','original_plate_lower','original_plate_upper','plate_exterior_vertical','internal_bridge_plate','foot_sole','foot_upper_attachment','foot_wall','plate_foot_attachment'}
  if self.B.completions:required|={'completion_bridge_lower','completion_bridge_upper'}
  self.E.check(required<=set(self.role_counts),'PROOF_INCOMPLETE','ROLE_LEDGER_INCOMPLETE',{'missing':sorted(required-set(self.role_counts))});self.E.emit('role_inventory_result',{'counts':dict(self.role_counts),'completion_roles_not_applicable_only_if_Q_empty':not self.B.completions,'reference_labels_never_replaced':True});self.E.completed.append('complete_15_role_inventory')

 def exterior_band_support(self,record,star,sim):
  E=self.E
  for stage,triangle in [('star',star),('simulated',sim)]:
   n=cross3(sub(triangle[1],triangle[0]),sub(triangle[2],triangle[0]));E.check(n!=(0,0,0),'REPRESENTATION_INFEASIBLE','EXTERIOR_BAND_DEGENERATE',record);axis=max(range(3),key=lambda k:abs(n[k]));pr=lambda v:tuple(v[k] for k in range(3) if k!=axis);domain=[pr(v) for v in triangle];pieces=[]
   for face in self.R.faces:
    if face['part_id']!='B26.inner.1' or face['role']!='side':continue
    xyz=face[stage]
    if not all(dot(n,sub(v,triangle[0]))==0 for v in xyz):continue
    E.reserve('pair_leaves_exterior_band');hit=clip_triangle(domain,[pr(v) for v in xyz])
    if len(hit)>=3 and area(hit)!=0:
     if area(hit)<0:hit.reverse()
     pieces.append(hit)
   self.partition(pieces,domain,record['id']+'.'+stage)
   E.emit('exterior_band_actual_support',{'id':record['id']+'.'+stage,'domain':domain,'actual_face_partition':pieces,'stage':stage,'exterior_not_virtual_internal':True})
