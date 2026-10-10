"""B46 full bridge construction. Called only inside the registered production worker."""
from exact_math import *
from atlas import centroid,merge_rings
from planar import arrange,strict_ears

def affine_field(uv,xyz):
 return tuple(plane([(p[0],p[1],v[k]) for p,v in zip(uv,xyz)]) for k in range(len(xyz[0])))
def evaluate(field,p):return tuple(height(f,p) for f in field)
def normal(field):return cross3(tuple(f[0] for f in field),tuple(f[1] for f in field))
def same_plane(a,b):return cross3(a,b)==(0,0,0) and dot(a,b)>0
def sign(x):return (x>0)-(x<0)

class CoherentBridge:
 def __init__(self,bridge,E,expected_surface_count=1840):
  self.expected_surface_count=expected_surface_count;self.original=bridge;self.E=E;self.surfaces=[];self.charts=[];self.patches=[];self.side_segments=[];self.completions=[];self.edge_records=[];self.region_of_patch={};self.side_nodes=set()
 def construct(self):
  E=self.E;E.progress('bridge_original_parameter_fields')
  for s in self.original['surfaces']:
   E.reserve('events');uv=[vec(p) for p in s['local_tw']];xyz=[vec(p) for p in s['bottom_vertices']]
   E.check(len(uv)==len(xyz)==3 and area(uv)!=0,'PROOF_INCOMPLETE','ORIGINAL_U_DEGENERATE',{'id':s['id']})
   f=affine_field(uv,xyz);self.surfaces.append({'id':s['id'],'uv':uv,'xyz':xyz,'field':f,'b':f[2],'normal':normal(f),'box':bbox(uv)})
  self.surfaces.sort(key=lambda s:s['id']);ids=[s['id'] for s in self.surfaces]
  E.check(len(set(ids))==self.expected_surface_count and all(isinstance(i,int) for i in ids),'EXECUTION_ERROR','ORIGINAL_INTEGER_IDS',{'count':len(ids)})
  pts=[p for s in self.surfaces for p in s['uv']];self.t0,self.t1=min(p[0] for p in pts),max(p[0] for p in pts);self.w0,self.w1=min(p[1] for p in pts),max(p[1] for p in pts)
  self.R=[(self.t0,self.w0),(self.t1,self.w0),(self.t1,self.w1),(self.t0,self.w1)];self.L=ring(self.original['local_boundary'])
  E.check(len(self.L)==4 and self.t1>self.t0 and self.w1>self.w0,'PROOF_INCOMPLETE','R_L_CORNER_INVALID',{'R':self.R,'L':self.L})
  for ci,idx in enumerate([(0,1,2),(0,2,3)]):
   uv=[self.R[i] for i in idx];xy=[self.L[i] for i in idx];E.check(area(xy)>0,'PROOF_INCOMPLETE','P_ORIENTATION_INVALID',{'chart':ci,'xy':xy})
   f=affine_field(uv,xy);inv=affine_field(xy,uv);chart={'id':ci,'uv':uv,'xy':xy,'field':f,'inverse':inv,'determinant':area(xy)/area(uv)};self.charts.append(chart);E.emit('parameter_chart',chart)
  hit=clip_triangle(self.charts[0]['xy'],self.charts[1]['xy']);E.check(len(hit)<3 or area(hit)==0,'PROOF_INCOMPLETE','P_CHART_OVERLAP',{'intersection':hit})
  segments=[];isolated=[]
  for s in self.surfaces:
   for k,(a,b) in enumerate(edges(s['uv'])):segments.append(('U.%d.%d'%(s['id'],k),a,b))
  for k,(a,b) in enumerate(edges(self.R)):segments.append(('R.%d'%k,a,b))
  segments.append(('P.diagonal',self.R[0],self.R[2]))
  for side in ['left','right','start','end']:
   saved=self.original['boundary_curves'][side];ss=saved['segments'];A=Q(ss[0]['a']);B=Q(ss[-1]['b']);E.check(B>A,'PROOF_INCOMPLETE','SIDE_RANGE_INVALID',{'side':side})
   for j,s in enumerate(ss):
    E.check(Q(s['a'])<Q(s['b']),'PROOF_INCOMPLETE','SIDE_SEGMENT_INVALID',{'side':side,'index':j})
    if j:
     prev=ss[j-1];E.check(Q(prev['b'])==Q(s['a']) and vec(prev['world_b'])==vec(s['world_a']),'PROOF_INCOMPLETE','SIDE_PARAMETER_XY_JOIN_INVALID',{'side':side,'index':j,'left':prev,'right':s})
    q0,q1=(Q(s['a'])-A)/(B-A),(Q(s['b'])-A)/(B-A);ua,ub=self.side_uv(side,q0),self.side_uv(side,q1)
    rec={'id':'bridge.'+side+'.%04d'%j,'side':side,'index':j,'raw':s,'raw_length':saved['length'],'A':A,'B':B,'q':[q0,q1],'uv':[ua,ub],'original_xyz':[vec(list(s['world_a'])+[s['za']]),vec(list(s['world_b'])+[s['zb']])],'reference_direction':'a_to_b','oriented_boundary_direction':1 if side in ('left','end') else -1,'Z_equality_required':False}
    self.side_segments.append(rec);E.emit('side_chain',rec)
    for endpoint,u in enumerate((ua,ub)):isolated.append((rec['id']+'.%d'%endpoint,u));self.side_nodes.add(u)
  self.atoms,self.nodes,self.edges=arrange(self.R,segments,isolated,E)
  self.h={};self.node_sources={};self.h_protected=set(self.side_nodes)
  for u in sorted(self.nodes):
   E.tick();owners=[]
   for s in self.surfaces:
    if separated(bbox([u]),s['box']) is not None:continue
    E.reserve('pair_leaves_node_reference')
    if locate(u,s['uv'])>=0:owners.append(s)
   E.check(bool(owners),'PROOF_INCOMPLETE','PARAMETER_ATLAS_INCOMPLETE',{'node':u,'sources':sorted(self.nodes[u])})
   self.h[u]=height(owners[0]['b'],u);self.node_sources[u]=[s['id'] for s in owners]
   if any(not same_plane(owners[0]['normal'],s['normal']) for s in owners[1:]):self.h_protected.add(u)
   provenance=[]
   for source in owners:
    for index,p in enumerate(source['uv']):
     if p==u:provenance.append((source['id'],index,0))
    for index,(a,b) in enumerate(edges(source['uv'])):
     if between(u,a,b):provenance.append((source['id'],index,1))
   provenance=sorted(set(provenance))
   E.emit('structural_node',{'node_key':u,'all_source_keys':provenance,'auxiliary_arrangement_sources':sorted(self.nodes[u]),'closed_U_container_ids':self.node_sources[u],'all_original_Z_values':[(s['id'],height(s['b'],u)) for s in owners],'selected_min_integer_id':owners[0]['id'],'h_exact':self.h[u]})
  self.atom_owners={};self.htris=[]
  for atom in self.atoms:
   E.progress('bridge_fixed_h_ears');ts=strict_ears(atom['outer'],atom['holes'],self.h,self.h_protected,E,atom['id'])
   allowners=None
   for t in ts:
    m=centroid(t);owners=[s for s in self.surfaces if locate(m,s['uv'])>=0]
    E.check(bool(owners),'PROOF_INCOMPLETE','PARAMETER_ATLAS_INCOMPLETE',{'atom':atom['id'],'triangle':t})
    for s in owners:E.check(all(locate(p,s['uv'])>=0 for p in t),'PROOF_INCOMPLETE','U_BOUNDARY_UNSPLIT',{'atom':atom['id'],'surface':s['id'],'triangle':t})
    current=tuple(s['id'] for s in owners)
    if allowners is None:allowners=current
    E.check(current==allowners,'PROOF_INCOMPLETE','ATOM_SOURCE_LABEL_INCONSISTENT',{'atom':atom['id']})
    choices=[c for c in self.charts if all(locate(p,c['uv'])>=0 for p in t)]
    E.check(len(choices)==1,'PROOF_INCOMPLETE','P_DIAGONAL_UNSPLIT',{'triangle':t})
    chart=choices[0];xy=[evaluate(chart['field'],p) for p in t];hp=plane([(p[0],p[1],self.h[p]) for p in t]);wp=plane([(p[0],p[1],self.h[u]) for p,u in zip(xy,t)])
    E.reserve('events');patch={'id':len(self.patches),'atom_id':atom['id'],'uv':t,'xy':xy,'h':hp,'W':wp,'P_id':chart['id'],'owner_ids':current,'box':bbox(xy)};self.patches.append(patch);E.emit('world_chart',patch)
   self.atom_owners[atom['id']]=allowners
  self.classify_original_edges();self.make_regions();self.find_completion()
  E.completed.append('full_R_P_h_W_Q_construction')
 def side_uv(self,side,q):
  t=self.t0+q*(self.t1-self.t0);w=self.w0+q*(self.w1-self.w0)
  return {'left':(t,self.w0),'right':(t,self.w1),'start':(self.t0,w),'end':(self.t1,w)}[side]
 def P(self,u):
  choices=[c for c in self.charts if locate(u,c['uv'])>=0];self.E.check(bool(choices),'PROOF_INCOMPLETE','P_UNDEFINED',{'u':u});vals=[evaluate(c['field'],u) for c in choices];self.E.check(len(set(vals))==1,'PROOF_INCOMPLETE','P_SHARED_TRACE_MISMATCH',{'u':u,'values':vals});return vals[0]
 def W(self,p):
  choices=[c for c in self.patches if locate(p,c['xy'])>=0];self.E.check(bool(choices),'PROOF_INCOMPLETE','W_UNDEFINED',{'p':p});vals=[height(c['W'],p) for c in choices];self.E.check(len(set(vals))==1,'PROOF_INCOMPLETE','h_TRACE_MISMATCH',{'p':p,'values':vals});return vals[0]
 def classify_original_edges(self):
  E=self.E;byid={s['id']:s for s in self.surfaces};self.barriers=set();patch_edges={}
  for p in self.patches:
   for a,b in edges(p['uv']):patch_edges.setdefault(tuple(sorted((a,b))),[]).append(p)
  edge_sides={}
  for atom in self.atoms:
   for loop in [atom['outer']]+atom['holes']:
    for u,v in edges(loop):
     key=tuple(sorted((u,v)));left,right=edge_sides.setdefault(key,([],[]));target=left if u==key[0] else right;target.extend(self.atom_owners[atom['id']])
  for key,sources in sorted(self.edges.items()):
   a,b=key;left,right=edge_sides.get(key,([],[]))
   left=sorted(set(left));right=sorted(set(right));pairs=[(byid[i],byid[j]) for i in left for j in right]
   orig=[{'left_id':s['id'],'right_id':t['id'],'left_field':s['field'],'right_field':t['field'],'left_normal':s['normal'],'right_normal':t['normal'],'left_trace':[evaluate(s['field'],a),evaluate(s['field'],b)],'right_trace':[evaluate(t['field'],a),evaluate(t['field'],b)]} for s,t in pairs]
   folds=[(s,t) for s,t in pairs if not same_plane(s['normal'],t['normal'])]
   is_boundary=not left or not right;classification='protected_identity_interface' if is_boundary else ('protected_fold' if folds else 'diagnostic_same_field')
   signs=[]
   for s,t in folds:
    ta=sub(evaluate(s['field'],b),evaluate(s['field'],a));tb=sub(evaluate(t['field'],b),evaluate(t['field'],a));sa=sign(dot(ta,cross3(s['normal'],t['normal'])));sb=sign(dot(tb,cross3(s['normal'],t['normal'])))
    E.check(sa==sb and sa!=0,'PROOF_INCOMPLETE','REFERENCE_FOLD_FRAME_UNRESOLVED',{'edge':key,'left':s['id'],'right':t['id'],'signs':[sa,sb],'original_one_sided':orig});signs.append(sa)
   E.check(len(set(signs))<=1,'PROOF_INCOMPLETE','REFERENCE_FOLD_FRAME_UNRESOLVED',{'edge':key,'signs':signs,'original_one_sided':orig})
   if not is_boundary and not folds:
    for s,t in pairs:
     delta=[sub(evaluate(s['field'],p),evaluate(t['field'],p)) for p in (a,b)]
     E.check(dot(s['normal'],delta[0])==dot(s['normal'],delta[1]),'PROOF_INCOMPLETE','REFERENCE_INTERFACE_SEMANTICS_UNRESOLVED',{'edge':key,'left':s['id'],'right':t['id'],'trace_residuals':delta})
   if classification.startswith('protected'):self.barriers.add(key)
   rec={'id':'parameter.edge.%06d'%len(self.edge_records),'uv':key,'world':[self.P(a),self.P(b)],'sources':sorted(sources),'left_reference_ids':left,'right_reference_ids':right,'original_one_sided':orig,'original_class':classification,'original_bend_sign':signs[0] if signs else None,'parallel_constant_trace_residual':'kept_as_multireference_error_not_new_step' if not folds and not is_boundary else None};self.edge_records.append(rec);E.emit('original_edge_classification',rec)
  E.completed.append('original_protected_edge_derivation')
 def make_regions(self):
  E=self.E;parent=list(range(len(self.patches)))
  def find(i):
   while parent[i]!=i:i=parent[i]
   return i
  incid={}
  for p in self.patches:
   for a,b in edges(p['uv']):incid.setdefault(tuple(sorted((a,b))),[]).append(p['id'])
  for edge,ids in incid.items():
   E.check(len(ids)<=2,'PROOF_INCOMPLETE','h_EDGE_NONMANIFOLD',{'edge':edge,'patches':ids})
   if len(ids)==2 and not any(between(edge[0],a,b) and between(edge[1],a,b) for a,b in self.barriers):parent[find(ids[1])]=find(ids[0])
  roots=sorted({find(i) for i in parent})
  self.region_of_patch={i:roots.index(find(i)) for i in range(len(parent))}
  self.protected_world_points={self.P(p) for edge in self.barriers for p in edge}|{self.P(p) for p in self.side_nodes}
  for p in self.patches:p['candidate_region']=self.region_of_patch[p['id']]
  E.emit('fixed_K_region_definition',{'method':'maximal_patch_components_across_nonprotected_edges_then_boundary_only_retriangulation_with_W_lift','patch_regions':self.region_of_patch,'no_alternate':True})
 def find_completion(self):
  E=self.E;E.progress('full_world_Q_strata')
  old=[{'id':s['id'],'xy':[p[:2] for p in s['xyz']]} for s in self.surfaces]
  for patch in self.patches:
   missing=[patch['xy']]
   for s in old:
    if separated(patch['box'],bbox(s['xy'])) is not None:continue
    new=[]
    for domain in missing:
     E.reserve('pair_leaves_Q');pieces=convex_subtract(domain,s['xy']);E.reserve('events',len(pieces));new.extend(pieces)
    missing=new
    if not missing:break
   for domain in missing:
    E.reserve('events');rec={'id':'completion.%06d'%len(self.completions),'patch_id':patch['id'],'dimension':2,'domain':domain,'domain_semantics':'positive_Q_interior_with_closed_certificate_support; exact_boundary_membership_in_Q_boundary_strata','lower_W':patch['W'],'upper_W':shifted(patch['W'],Q(3)),'derived_from':{'P':patch['P_id'],'h_patch':patch['id'],'original_owner_ids':patch['owner_ids']}};self.completions.append(rec);E.emit('completion_target',rec)
  # All old T are closed finite triangles. Their complement in L is relatively open.
  # Hence every uncovered edge/point belongs to the closure of a positive Q cell;
  # enumerate its boundary arrangement and label exact closed membership separately.
  lines=[('L.%d'%i,a,b) for i,(a,b) in enumerate(edges(self.L))]
  for s in old:
   for j,(a,b) in enumerate(edges(s['xy'])):lines.append(('T.%d.%d'%(s['id'],j),a,b))
  for q in self.completions:
   for j,(a,b) in enumerate(edges(q['domain'])):lines.append((q['id']+'.%d'%j,a,b))
  for sid,a,b in lines:
   if not any(sid.startswith(prefix) for prefix in ('L.','completion.')):continue
   knots={a,b}
   for _,u,v in lines:
    E.reserve('pair_leaves_Q_strata')
    if separated(bbox([a,b]),bbox([u,v])) is None:knots.update(intersections(a,b,u,v))
   seq=sorted(knots,key=lambda p:dot(sub(p,a),sub(b,a)))
   for p in seq:
    E.reserve('events');owners=[s['id'] for s in old if locate(p,s['xy'])>=0];E.emit('Q_boundary_strata',{'dimension':0,'point':p,'old_closed_owners':owners,'new_target_required':not owners,'boundary_source':sid})
   for u,v in zip(seq,seq[1:]):
    m=mul(add(u,v),Q(1,2));owners=[s['id'] for s in old if locate(m,s['xy'])>=0];E.reserve('edge_segments');E.emit('Q_boundary_strata',{'dimension':1,'edge':[u,v],'old_closed_owners':owners,'new_target_required':not owners,'boundary_source':sid})
 def install_references(self,refs):
  result=[]
  for p in self.patches:
   for role,off in [('lower',Q(0)),('upper',Q(3))]:
    rid='B26.inner.1.common.%06d.%s'%(p['id'],role);rec={'id':rid,'kind':'bridge_common','part_id':'B26.inner.1','surface_role':role,'field':shifted(p['W'],off),'domain':[p['xy']],'source_id':None,'derived_from':'common.%06d'%p['id'],'offset':off,'surface_branch':'exterior_or_attachment_by_full_domain_partition','candidate_region':p['candidate_region'],'patch_id':p['id']};refs[rid]=rec;self.E.emit('references',rec)
    if role=='lower':result.append(rec)
  return result
