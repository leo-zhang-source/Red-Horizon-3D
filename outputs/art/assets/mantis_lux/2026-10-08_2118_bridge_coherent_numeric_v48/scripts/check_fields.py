"""Protected plate field/support interfaces derived before looking at finite K."""
from collections import defaultdict
from exact_math import *
from coherent_bridge import same_plane,sign

def line_key(a,b):
 d=sub(b,a);axis=0 if d[0] else 1;v=mul(d,Q(1,d[axis]));return (axis,v,cross(v,a))

def derive(cells,E):
 expected=[]
 for pid,cs in cells.items():
  lines=defaultdict(list)
  for c in cs:
   for a,b in edges(c['poly']):
    if a==b:continue
    E.reserve('edge_segments');lines[line_key(a,b)].append((a,b,c))
  for key,segments in sorted(lines.items()):
   axis=key[0];ordered=sorted(segments,key=lambda x:min(x[0][axis],x[1][axis]))
   for i,(a,b,c) in enumerate(ordered):
    for u,v,d in ordered[i+1:]:
     if min(u[axis],v[axis])>=max(a[axis],b[axis]):break
     E.reserve('pair_leaves_field_interfaces')
     if c['id']==d['id'] or c['inside_bridge'] or d['inside_bridge']:continue
     if (b[axis]-a[axis])*(v[axis]-u[axis])>=0:continue
     hits=intersections(a,b,u,v)
     if len(hits)!=2 or hits[0]==hits[1]:continue
     if c['field']==d['field'] and c['highest_field']==d['highest_field']:continue
     x,y=sorted(hits);left,right=(c,d) if dot(sub(b,a),sub(y,x))>0 else (d,c);nl=(-left['field'][0],-left['field'][1],Q(1));nr=(-right['field'][0],-right['field'][1],Q(1));fold=not same_plane(nl,nr);sa=(x[0],x[1],height(left['field'],x));sb=(y[0],y[1],height(left['field'],y));bend=sign(dot(sub(sb,sa),cross3(nl,nr))) if fold else None
     E.check(not fold or bend!=0,'PROOF_INCOMPLETE','PLATE_FOLD_FRAME_UNRESOLVED',{'part':pid,'edge':[x,y],'fields':[left['field'],right['field']]})
     rec={'id':'plate.expected.%06d'%len(expected),'part_id':pid,'xy':[x,y],'left':{'cell':left['id'],'references':left['references'],'field':left['field'],'H':left['highest_field']},'right':{'cell':right['id'],'references':right['references'],'field':right['field'],'H':right['highest_field']},'class':'protected_fold' if fold else 'protected_identity_interface','bend_sign':bend,'derived_from_original_cells_before_K':True};expected.append(rec);E.emit('expected_plate_interfaces',rec)
 return expected

def check(R,expected,E):
 inc=defaultdict(list)
 for f in R.faces:
  for i,j in edges(f['vertex_ids']):inc[tuple(sorted((i,j)))].append(f)
 for er in expected:
  a,b=er['xy'];d=sub(b,a);axis=0 if d[0] else 1
  for layer in ('lower','upper'):
   chain=[]
   for (i,j),fs in inc.items():
    vi,vj=R.V[i],R.V[j]
    if vi['key'][:2]!=(er['part_id'],layer) or vj['key'][:2]!=(er['part_id'],layer):continue
    u,v=vi['V_star'][:2],vj['V_star'][:2]
    if u!=v and between(u,a,b) and between(v,a,b):
     t0,t1=(u[axis]-a[axis])/d[axis],(v[axis]-a[axis])/d[axis]
     if t0>t1:t0,t1,i,j=t1,t0,j,i
     chain.append((t0,t1,i,j))
   chain.sort();cursor=Q(0)
   for t0,t1,i,j in chain:
    E.check(t0==cursor and t1>t0,'PROOF_INCOMPLETE','PLATE_INTERFACE_CHAIN_OVERLAP',{'id':er['id'],'layer':layer,'chain':chain});cursor=t1
    fs=[f for f in inc[tuple(sorted((i,j)))] if f['role']==layer];fields=[]
    for f in fs:
     n=cross3(sub(f['star'][1],f['star'][0]),sub(f['star'][2],f['star'][0]));ns=cross3(sub(f['simulated'][1],f['simulated'][0]),sub(f['simulated'][2],f['simulated'][0]));orientation=sign(n[2]);n=mul(n,orientation);ns=mul(ns,orientation);other=next(p for p in f['star'] if p[:2] not in (R.V[i]['V_star'][:2],R.V[j]['V_star'][:2]));side=sign(cross(d,sub(other[:2],a)));fields.append({'face':f['id'],'star_normal':n,'sim_normal':ns,'side':side})
    rec=dict(er,role=layer,actual_edge_ids=[i,j],actual_chain=chain,K_one_sided=fields);E.emit('edge_classification_v2',rec)
    if er['class']=='protected_fold':
     E.check(len(fields)==2 and fields[0]['side']*fields[1]['side']==-1,'PROOF_INCOMPLETE','PLATE_FOLD_SIDES_MISSING',rec);l=next(f for f in fields if f['side']>0);r=next(f for f in fields if f['side']<0);E.check(not same_plane(l['star_normal'],r['star_normal']) and not same_plane(l['sim_normal'],r['sim_normal']),'REPRESENTATION_INFEASIBLE','PLATE_FOLD_FLATTENED',rec);tau=sub(R.V[j]['V_star'],R.V[i]['V_star']);E.check(sign(dot(tau,cross3(l['star_normal'],r['star_normal'])))==er['bend_sign'],'REPRESENTATION_INFEASIBLE','PLATE_FOLD_SIGN_CHANGED',rec)
   E.check(cursor==1,'PROOF_INCOMPLETE','PLATE_INTERFACE_CHAIN_INCOMPLETE',{'id':er['id'],'layer':layer,'chain':chain})
 for (i,j),fs in inc.items():
  if len(fs)!=2 or fs[0]['part_id']!=fs[1]['part_id'] or fs[0]['role']!=fs[1]['role'] or fs[0]['role'] not in ('lower','upper'):continue
  a,b=R.V[i]['V_star'][:2],R.V[j]['V_star'][:2];mid=mul(add(a,b),Q(1,2));pid=fs[0]['part_id']
  if pid=='B26.inner.1' and locate(mid,R.coherent.L)>=0:continue
  protected=[r for r in expected if r['part_id']==pid and r['class']=='protected_fold' and between(a,*r['xy']) and between(b,*r['xy'])]
  if protected:continue
  normals=[cross3(sub(f['star'][1],f['star'][0]),sub(f['star'][2],f['star'][0])) for f in fs]
  E.check(same_plane(*normals),'REPRESENTATION_INFEASIBLE','UNAPPROVED_PLATE_RIDGE_REQUIRED',{'edge':[i,j],'faces':[f['id'] for f in fs],'normals':normals})
 E.completed.append('original_plate_field_support_edges')
