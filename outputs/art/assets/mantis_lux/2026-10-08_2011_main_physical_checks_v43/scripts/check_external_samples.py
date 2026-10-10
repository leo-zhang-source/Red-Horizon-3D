"""Complete actual B42 sampled surfaces against full frozen external inventory."""
from actual_adapter import *
from exact_triangles import triangle_relation
import numpy as np,time
T=time.monotonic();records=[]
for n,d in external_meshes().items():
 a=np.asarray(mesh_tri(d));records.append((n,a,a.min(axis=1),a.max(axis=1),a.min(axis=(0,1)),a.max(axis=(0,1))))
checks=[];conflicts=[];tested=0;unknown=[];finished_poses=[]
for row in POSES:
 pose=pose_data(row);assert len(pose['objects'])==25
 for n in sorted(owned):
  q=pose['objects'][n]
  if q['type']!='MESH':continue
  d=actual_pose_mesh(q);a=np.asarray(mesh_tri(d));lo=a.min(axis=1);hi=a.max(axis=1);alo=lo.min(axis=0);ahi=hi.max(axis=0);pairs=0;hits=[]
  for en,b,bl,bh,elo,ehi in records:
   if np.any(ahi<elo) or np.any(ehi<alo):continue
   # All triangle AABBs, chunked only for bounded RAM; comparisons are exact stored floats.
   for start in range(0,len(b),256):
    ix,jx=np.where(np.all(lo[:,None,:]<=bh[None,start:start+256,:],axis=2)&np.all(bl[None,start:start+256,:]<=hi[:,None,:],axis=2));pairs+=len(ix)
    for i,j in zip(ix,jx+start):
     answer=triangle_relation(a[i],b[j]);tested+=1
     if answer['status']!='separated':
      hit={'neighbor':en,'owned_triangle':int(i),'external_triangle':int(j),'classification':answer,'owned_vertices':a[i].tolist(),'external_vertices':b[j].tolist()};hits.append(hit)
  checks.append({'part':n,'pose':row['index'],'yaw':row['yaw'],'pitch':row['pitch'],'triangle_pairs':pairs,'nonseparated_count':len(hits)})
  for hit in hits:(unknown if hit['classification']['status']=='unknown_degenerate' else conflicts).append({'part':n,'pose':row['index'],'yaw':row['yaw'],'pitch':row['pitch'],'witness':hit})
  if hits:break
 finished_poses.append(row['index']);print('POSE',row['index'],'checks',len(checks),'conflicts',len(conflicts),'unknown',len(unknown),flush=True)
 if conflicts or unknown:break
out={'status':'failed_or_unknown' if conflicts or unknown else 'sampled_external_surface_pass','current_objects':1938,'protected_objects':1913,'restored_refs':22,'external_meshes':len(records),'external_triangles':sum(len(r[1]) for r in records),'actual_pose_source':'B42 frozen actual world vertices; no ideal transformed substitutes','checks':checks,'conflicts':conflicts,'unknown':unknown,'exact_triangle_pairs_tested':tested,'poses_started':finished_poses,'not_started_poses':[q['index'] for q in POSES if q['index'] not in finished_poses],'seconds':time.monotonic()-T,'method':'Full inventory object/triangle AABB broad phase; all candidate pairs use exact dyadic integer triangle SAT with coplanar in-plane axes. Contact counts as a hit, no object-name exemption.','limits':['Samples only, not continuous','Boundary triangles only, solid containment separate','A first hit is evidence for C classification; no model modification']}
(RUN/'data/external_samples.json').write_text(json.dumps(out,indent=2));assert not conflicts and not unknown
assert len(checks)==117*22
