from strict_json_schema import encode_json
from pathlib import Path
import sys,json,time,math
sys.dont_write_bytecode=True
import numpy as np
from actual_adapter import *
T=time.monotonic();full=F;proposal=proposed(full)
assert len(full['current'])==1938 and len(full['restored'])==22
owned=set(json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json').read_text())['objects'])
external={n:d for n,d in full['current'].items() if n not in owned and d['type']=='MESH'};external.update(full['restored']);records=[]
for n,d in external.items():
 if d['type']!='MESH':continue
 a=np.array(mesh_tri(d));records.append((n,a,a.min(axis=1),a.max(axis=1),a.min(axis=(0,1)),a.max(axis=(0,1))))
def collisions(a,b):
 # Convex triangle SAT, including coplanar in-plane edge normals. Broad phase is independent AABB.
 ea=np.roll(a,-1,axis=1)-a;eb=np.roll(b,-1,axis=1)-b;na=np.cross(ea[:,0],ea[:,1]);nb=np.cross(eb[:,0],eb[:,1]);axes=np.concatenate([na[:,None,:],nb[:,None,:],np.cross(ea[:,:,None,:],eb[:,None,:,:]).reshape(-1,9,3),np.cross(ea,na[:,None,:]),np.cross(eb,nb[:,None,:])],axis=1)
 length=np.linalg.norm(axes,axis=2);pa=np.einsum('nki,nji->nkj',axes,a);pb=np.einsum('nki,nji->nkj',axes,b);tol=length*1e-7
 separate=((pa.max(axis=2)<pb.min(axis=2)-tol)|(pb.max(axis=2)<pa.min(axis=2)-tol)) & (length>1e-15)
 return ~separate.any(axis=1)
# Controls do not approve geometry: one triangle crossing, separated, coplanar-overlap.
a=np.array([[[0.,0,0],[2,0,0],[0,2,0]]]*3);b=np.array([[[.5,.5,-1],[.5,.5,1],[1.5,.5,0]],[[0,0,1],[2,0,1],[0,2,1]],[[.2,.2,0],[.8,.2,0],[.2,.8,0]]]);assert collisions(a,b).tolist()==[True,False,True]
checks=[];conflicts=[];broadcount=0

def check(name,tris,label):
 global broadcount
 a=np.asarray(tris);lo=a.min(axis=1);hi=a.max(axis=1);alo=lo.min(axis=0);ahi=hi.max(axis=0);hits=[];pairs=0
 for en,b,bl,bh,elo,ehi in records:
  if np.any(ahi<elo-1e-7) or np.any(ehi<alo-1e-7):continue
  ix,jx=np.where(np.all(lo[:,None,:]<=bh[None,:,:]+1e-7,axis=2)&np.all(bl[None,:,:]<=hi[:,None,:]+1e-7,axis=2));pairs+=len(ix)
  if not len(ix):continue
  mask=collisions(a[ix],b[jx]);inds=np.where(mask)[0]
  if len(inds):hits.append({'neighbor':en,'count':len(inds),'triangle_pairs':[[int(ix[k]),int(jx[k])] for k in inds[:12]]})
 broadcount+=pairs
 if hits:conflicts.append({'part':name,'pose':label,'hits':hits})
 checks.append({'part':name,'pose':label,'aabb_triangle_pairs':pairs,'hit_neighbors':len(hits)})
fixed=['B14.laser.fitted_plinth','B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay'];rotating=[n for n in proposal if n not in fixed and n not in pitch_ids]
for n in fixed:check(n,proposal[n],{'fixed':True})
for yaw in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 for n in rotating:check(n,transform(proposal[n],yaw),{'yaw':yaw})
 for pitch in [0,2.5,5,7.5,10,12.5,15,17.5,20]:
  for n in sorted(pitch_ids):check(n,transform(proposal[n],yaw,pitch,True),{'yaw':yaw,'pitch':pitch})
 print('yaw',yaw,'checks',len(checks),'conflicts',len(conflicts),flush=True)
out={'status':'actual_reopened_geometry_sampled_math_checks','current_objects':len(full['current']),'non_target_objects':len(full['current'])-len(owned),'restored_objects':len(full['restored']),'external_meshes':len(records),'all_external_triangles':sum(len(r[1]) for r in records),'proposed_surface_counts':{n:len(t) for n,t in proposal.items()},'checks':checks,'conflicts':conflicts,'aabb_triangle_pairs':broadcount,'seconds':time.monotonic()-T,'limitations':['This stage is sampled only; separate continuous_envelope.py recomputes complete1090intervals on actual geometry','triangle surfaces only; complete solid containment not proven','All candidate triangles come from registered R3 actual evaluated extraction; raw preservation and support topology checked separately','all actual source/context mesh triangles considered, no spatial ROI omission','touching boundaries count as hits; no broad object exemption']}
(RUN/'data/full_context_preflight_schema2.json').write_text(encode_json(out,indent=2));print(encode_json({k:v for k,v in out.items() if k not in ['checks','conflicts']},indent=2));print('CONFLICTS',encode_json(conflicts[:8],indent=2))
assert len(records)==1857 and sum(len(r[1]) for r in records)==96573
assert not conflicts,'Actual sampled external contacts/crossings: stop'
