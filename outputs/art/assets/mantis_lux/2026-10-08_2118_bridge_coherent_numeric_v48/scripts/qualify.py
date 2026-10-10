"""Frozen target and complete original-source qualification, before representation construction."""
from exact_math import *
from atlas import split_domains,highest_split,centroid

def source_id(s):return s['source_object']+'.triangle.%06d'%s['triangle_index']
def ref_field(pl,offset):return shifted(tuple(Q(x) for x in pl),offset)
def load_inventory(source,proposal,bridge,E):
 raw=[]
 for obj,d in sorted(source.items()):
  for i,t in enumerate(d['triangles']):
   v=[vec(d['vertices'][j]) for j in t['vertex_indices']];pl=plane(v);xy=[p[:2] for p in v];rid=obj+'.triangle.%06d'%i
   E.check(cross3(sub(v[1],v[0]),sub(v[2],v[0]))!=(0,0,0),'PROOF_INCOMPLETE','ORIGINAL_DEGENERATE_3D_TRIANGLE',{'id':rid,'vertices':v})
   rec={'id':rid,'object_id':obj,'triangle_index':i,'polygon_index':t['polygon_index'],'xyz':v,'xy':xy,'plane':pl,'box':bbox(xy),'box3':bbox(v),'projection_dimension':2 if pl is not None else (1 if len(set(xy))>1 else 0)};raw.append(rec)
   E.emit('original_sources',dict(rec,vertex_indices=t['vertex_indices'],vertices_binary64_hex=[[bithex(x,64) for x in p] for p in v],vertices_Q=v,z_interval=[min(p[2] for p in v),max(p[2] for p in v)]))
 # Exact shared 3D edges identify continuous original sheets; no height/proximity welding.
 parent=list(range(len(raw)));edge_owner={}
 def find(i):
  while parent[i]!=i:i=parent[i]
  return i
 for i,r in enumerate(raw):
  for a,b in edges(r['xyz']):
   key=(r['object_id'],tuple(sorted((a,b))))
   if key in edge_owner:parent[find(i)]=find(edge_owner[key])
   else:edge_owner[key]=i
 for i,r in enumerate(raw):r['sheet_id']=r['object_id']+'.component.%06d'%find(i)
 E.emit('source_sheet_connectivity',{'id':'original_sheets','triangles':[{'id':r['id'],'sheet_id':r['sheet_id']} for r in raw],'rule':'same source object plus transitive exact shared 3D edge; no proximity merge'})
 parts=[p for plate in proposal['plates'].values() for p in plate['parts']]
 E.check(len(raw)==3863 and len(parts)==4 and sum(len(p['source_pieces']) for p in parts)==87 and sum(len(p['feet']) for p in parts)==12 and len(bridge['surfaces'])==1840,'EXECUTION_ERROR','fixed_inventory_count',{})
 refs={};feet={};br=[]
 for p in parts:
  for i,s in enumerate(p['source_pieces']):
   base=p['id']+'.declared.%04d'%i
   E.emit('declared_sources',{'id':base,'part_id':p['id'],'source':s['source'],'plane':tuple(Q(x) for x in s['plane']),'domain':s['polygon'],'derived_ids':[base+'.lower',base+'.upper']})
   for role,offset in [('lower',Q(1,4)),('upper',Q(13,4))]:
    rid=base+'.'+role;rr=[ring(s['polygon']['boundary'])]+[ring(h) for h in s['polygon'].get('holes',[])];r={'id':rid,'kind':'plate_declared','surface_role':role,'derived_from':base,'offset':offset,'part_id':p['id'],'field':ref_field(s['plane'],offset),'domain':rr,'source_id':source_id(s['source']),'surface_branch':'exterior_or_attachment_by_full_domain_partition'};refs[rid]=r;E.emit('references',r)
  for f in p['feet']:
   feet[f['id']]={'id':f['id'],'part_id':p['id'],'domain':[ring(f['polygon_xy'])],'source_id':source_id(f['source']),'sole':ref_field(f['plane'],Q(1,200)),'upper':ref_field(f['plane'],Q(1,4))}
   for role,field in [('sole',feet[f['id']]['sole']),('internal_attachment',feet[f['id']]['upper'])]:
    rid=f['id']+'.'+role;r={'id':rid,'kind':'foot_'+role,'surface_role':role,'derived_from':f['id'],'offset':Q(1,200) if role=='sole' else Q(1,4),'part_id':p['id'],'field':field,'domain':feet[f['id']]['domain'],'source_id':feet[f['id']]['source_id'],'surface_branch':'internal_attachment' if role=='internal_attachment' else 'exterior'};refs[rid]=r;E.emit('references',r)
 for s in bridge['surfaces']:
  v=[vec(p) for p in s['bottom_vertices']];pl=plane(v);E.check(pl is not None,'DESIGN_CONFLICT','bridge_vertical_target',{'surface':s['id']});rr=[ring(v)];stored=tuple(Q(x) for x in s['bottom_plane']);residual=[height(stored,p[:2])-p[2] for p in v]
  E.emit('bridge_plane_audit',{'id':'bridge.audit.%04d'%s['id'],'surface':s['id'],'bottom_vertices':v,'priority_field':pl,'stored_plane':stored,'residuals':residual,'extrema':[min(residual),max(residual)]})
  E.check(max(abs(x) for x in residual)<=Q(1,10000),'DESIGN_CONFLICT','bridge_saved_plane_residual',{'surface':s['id'],'residuals':residual})
  for role,offset in [('lower',Q(0)),('upper',Q(3))]:
   rid='B26.inner.1.bridge.%04d.%s'%(s['id'],role);r={'id':rid,'kind':'bridge','surface_role':role,'derived_from':'bridge.%04d'%s['id'],'offset':offset,'part_id':'B26.inner.1','field':shifted(pl,offset),'domain':rr,'source_id':None,'surface_branch':'exterior','original_surface_id':s['id']};refs[rid]=r;E.emit('references',r)
   if role=='lower':br.append(r)
 E.completed.append('fixed_inventory_and_derived_references')
 return raw,parts,refs,feet,br

def qualify_part(p,raw,refs,feet,br,bridge,E):
 pid=p['id'];domain=ring(p['geometry']['boundary']);E.check(not p['geometry'].get('holes'),'PROOF_INCOMPLETE','unexpected_approved_holes',{'part':pid})
 pb=bbox(domain);near=[r for r in raw if separated(pb,r['box']) is None];declared=sorted((r for r in refs.values() if r['part_id']==pid and r['kind']=='plate_declared' and r['surface_role']=='lower'),key=lambda r:r['id']);fs=sorted((f for f in feet.values() if f['part_id']==pid),key=lambda f:f['id']);bs=br if pid=='B26.inner.1' else [];local=ring(bridge['local_boundary']) if bs else None
 boundaries=[]
 for rid,rs in [(r['id'],[r['xy']]) for r in near]+[(r['id'],r['domain']) for r in declared+bs]+[(f['id'],f['domain']) for f in fs]:
  for j,rr in enumerate(rs):
   for k,(a,b) in enumerate(edges(rr)):boundaries.append((rid+'.edge.%d.%d'%(j,k),a,b))
 if local:
  for i,(a,b) in enumerate(edges(local)):boundaries.append(('bridge.perimeter.%d'%i,a,b))
 boundaries.sort(key=lambda x:x[0]);polys=split_domains(domain,boundaries,E);qualified=[];by_raw={r['id']:r for r in raw}
 for pi,poly in enumerate(polys):
  E.progress(pid+'.source_qualification');mid=centroid(poly)
  candidates=[r for r in near if r['plane'] is not None and locate(mid,r['xy'])>=0]
  E.check(bool(candidates),'DESIGN_CONFLICT','highest_source_undefined',{'part':pid,'domain':poly})
  for r in candidates:E.check(all(locate(v,r['xy'])>=0 for v in poly),'PROOF_INCOMPLETE','source_boundary_not_partitioned',{'part':pid,'source':r['id'],'domain':poly})
  for subpoly in highest_split(poly,candidates,E):
   mid=centroid(subpoly);winner=max(candidates,key=lambda r:height(r['plane'],mid));hp=winner['plane'];highest=[r['id'] for r in candidates if r['plane']==hp]
   E.check(all(all(height(hp,v)>=height(r['plane'],v) for v in subpoly) for r in candidates),'PROOF_INCOMPLETE','highest_order_incomplete',{'part':pid,'domain':subpoly})
   inside_bridge=local is not None and locate(mid,local)>=0;owners=[r for r in (bs if inside_bridge else declared) if covers(mid,r['domain'])]
   cellid=pid+'.atlas.%06d'%len(qualified)
   if inside_bridge:E.check(bool(owners),'DESIGN_CONFLICT','bridge_target_uncovered',{'cell':cellid,'domain':subpoly})
   if not owners:
    rid=cellid+'.gap.lower';owners=[{'id':rid,'kind':'gap_extension','part_id':pid,'field':shifted(hp,Q(1,4)),'source_id':winner['id'],'domain':[subpoly],'surface_role':'lower','derived_from':cellid+'.gap','offset':Q(1,4),'surface_branch':'exterior_or_attachment_by_full_domain_partition'}]
    for role,off in [('lower',Q(1,4)),('upper',Q(13,4))]:
     r=dict(owners[0],id=cellid+'.gap.'+role,field=shifted(hp,off),offset=off,surface_role=role);refs[r['id']]=r;E.emit('references',r)
   for o in owners:
    E.check(all(covers(v,o['domain']) for v in subpoly),'PROOF_INCOMPLETE','target_domain_boundary_incomplete',{'cell':cellid,'reference':o['id']})
    differences=[height(o['field'],v)-Q(1,4)-height(hp,v) for v in subpoly]
    rec={'id':cellid+'.'+o['id'],'scope_id':cellid,'reference_id':o['id'],'domain':subpoly,'candidate_sources':[r['id'] for r in candidates],'highest_ids':highest,'source_differences':[{'source':r['id'],'values':[height(hp,v)-height(r['plane'],v) for v in subpoly]} for r in candidates],'old_field_minus_H_extrema':[min(differences),max(differences)],'declared_source':o['source_id'],'vertical_source_ids':[r['id'] for r in near if r['plane'] is None and separated(bbox(subpoly),r['box']) is None]};E.emit('source_relations',rec)
    if o['kind']=='plate_declared':
     declared_raw=by_raw[o['source_id']]
     E.check(declared_raw['plane']==hp or declared_raw['sheet_id']==winner['sheet_id'],'PROOF_INCOMPLETE','SOURCE_LAYER_IDENTITY_NOT_PROVEN',{'cell':cellid,'reference':o['id'],'domain':subpoly,'declared_source':o['source_id'],'declared_raw_plane':declared_raw['plane'],'actual_highest_ids':highest,'actual_highest_plane':hp,'old_target_field':o['field'],'old_field_minus_H_extrema':[min(differences),max(differences)],'meaning':'Actual highest source is neither the same exact field nor connected by exact shared edges in the same frozen source object. No original field or historical identity was rewritten; semantic layer compatibility is unproven.'})
   owner=min(owners,key=lambda r:r['id']);onfeet=[f for f in fs if covers(mid,f['domain'])];E.check(len(onfeet)<=1,'DESIGN_CONFLICT','foot_positive_overlap',{'cell':cellid,'feet':[f['id'] for f in onfeet]})
   for f in onfeet:
    E.check(all(covers(v,f['domain']) for v in subpoly),'PROOF_INCOMPLETE','foot_boundary_not_partitioned',{'cell':cellid,'foot':f['id']})
    vals=[height(f['upper'],v)-height(owner['field'],v) for v in subpoly]
    E.check(max(abs(v) for v in vals)<=Q(1,50000),'REPRESENTATION_INFEASIBLE','internal_attachment_target_disagreement',{'cell':cellid,'foot':f['id'],'values':vals})
   cell={'id':cellid,'part_id':pid,'poly':subpoly,'references':[o['id'] for o in sorted(owners,key=lambda o:o['id'])],'field':owner['field'],'highest_field':hp,'highest_ids':highest,'foot_id':onfeet[0]['id'] if onfeet else None,'inside_bridge':inside_bridge,'candidate_region':owner.get('candidate_region')};qualified.append(cell);E.emit('atlas_cells',cell);closed_boundary_sources(cell,near,E)
 E.check(sum(area(c['poly']) for c in qualified)==abs(area(domain)),'PROOF_INCOMPLETE','physical_atlas_domain_area',{'part':pid,'expected':abs(area(domain)),'actual':sum(area(c['poly']) for c in qualified)})
 E.emit('atlas_domain_partition',{'id':pid+'.atlas_partition','domain':domain,'cell_ids':[c['id'] for c in qualified],'boundary_constraint_ids':[b[0] for b in boundaries],'proof':'initial exact ear triangulation plus recorded convex halfplane splits; every split preserves both closed halves and positive interiors without overlap'})
 E.completed.append(pid+'.source_qualification')
 return qualified

def source_height_at(r,p):
 if r['plane'] is not None:return height(r['plane'],p) if locate(p,r['xy'])>=0 else None
 values=[]
 for a,b in edges(r['xyz']):
  aa,bb=a[:2],b[:2]
  if aa==bb:
   if p==aa:values.extend([a[2],b[2]])
  elif between(p,aa,bb):
   k=next(k for k in range(2) if aa[k]!=bb[k]);t=(p[k]-aa[k])/(bb[k]-aa[k]);values.append(a[2]+t*(b[2]-a[2]))
 return max(values) if values else None

def closed_boundary_sources(cell,near,E):
 points=set(cell['poly'])
 for a,b in edges(cell['poly']):
  for r in near:
   E.reserve('pair_leaves_boundary')
   if separated(bbox([a,b]),r['box']) is None:
    for u,v in edges(r['xy']):points.update(intersections(a,b,u,v))
 for p in sorted(points):
  heights=[(source_height_at(r,p),r['id']) for r in near];heights=[(h,i) for h,i in heights if h is not None]
  E.check(bool(heights),'DESIGN_CONFLICT','closed_boundary_source_undefined',{'cell':cell['id'],'point':p})
  hi=max(h for h,i in heights);ids=[i for h,i in heights if h==hi];E.emit('boundary_highest',{'cell_id':cell['id'],'point':p,'highest_z':hi,'highest_ids':ids,'all_covering_heights':heights,'interior_H_at_point':height(cell['highest_field'],p)})
  if any('.gap.' in rid for rid in cell['references']):E.check(hi==height(cell['highest_field'],p),'DESIGN_CONFLICT','gap_extension_closed_boundary_layer_jump',{'cell':cell['id'],'point':p,'highest_z':hi,'interior_field_z':height(cell['highest_field'],p),'highest_ids':ids})
