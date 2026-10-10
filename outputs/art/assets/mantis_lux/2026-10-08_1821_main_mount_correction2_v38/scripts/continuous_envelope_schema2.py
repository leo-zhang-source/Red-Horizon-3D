from strict_json_schema import encode_json
"""Sufficient whole-interval surface-separation certificates, not interpolation sampling claims."""
import sys,json,math,time
sys.dont_write_bytecode=True
import numpy as np
from actual_adapter import *
T=time.monotonic();G=proposed(F)
owned=set(json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json').read_text())['objects']);external={n:d for n,d in F['current'].items() if n not in owned and d['type']=='MESH'};external.update(F['restored'])
records=[]
for n,d in external.items():
 if d['type']=='MESH':
  a=np.array(mesh_tri(d));records.append((n,a,a.min(axis=1),a.max(axis=1),a.min(axis=(0,1)),a.max(axis=(0,1))))
def certified(corners,mid,b,err):
 ea=np.roll(mid,-1,axis=1)-mid;eb=np.roll(b,-1,axis=1)-b;na=np.cross(ea[:,0],ea[:,1]);nb=np.cross(eb[:,0],eb[:,1]);axes=np.concatenate([na[:,None,:],nb[:,None,:],np.cross(ea[:,:,None,:],eb[:,None,:,:]).reshape(-1,9,3),np.cross(ea,na[:,None,:]),np.cross(eb,nb[:,None,:])],axis=1)
 length=np.linalg.norm(axes,axis=2);pa=np.einsum('nki,nji->nkj',axes,corners);pb=np.einsum('nki,nji->nkj',axes,b);margin=(err+1e-7)*length
 separation=((pa.max(axis=2)+margin<pb.min(axis=2))|(pb.max(axis=2)+margin<pa.min(axis=2)))&(length>1e-15)
 return separation.any(axis=1)
fixed=['B14.laser.fitted_plinth','B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay'];rows=[];unresolved=[];tested=0
for n,t in G.items():
 if n in fixed:continue
 opt=n in pitch_ids;v=np.asarray(t).reshape(-1,3)
 if opt:
  rp=np.linalg.norm(v-np.array(P['roots']['pitch']),axis=1).max();ry=rp+abs(P['roots']['pitch'][1]-P['roots']['yaw'][1])
 else:rp=0;ry=np.linalg.norm(v[:,:2]-np.array(P['roots']['yaw'][:2]),axis=1).max()
 for ya in range(-25,25,5):
  yb=ya+5
  for pa in ([i*2.5 for i in range(8)] if opt else [0]):
   pb=pa+2.5 if opt else 0;err=ry*math.radians(5)**2/8+rp*math.radians(pb-pa)**2/8+0.0001
   corners=np.stack([np.array(transform(t,y,p,opt)) for y,p in [(ya,pa),(yb,pa),(ya,pb),(yb,pb)]],axis=1).reshape(len(t),12,3);mid=np.array(transform(t,(ya+yb)/2,(pa+pb)/2,opt));lo=corners.min(axis=1)-err;hi=corners.max(axis=1)+err;alo=lo.min(axis=0);ahi=hi.max(axis=0);count=0;badcount=0
   for en,b,bl,bh,elo,ehi in records:
    if np.any(ahi<elo) or np.any(ehi<alo):continue
    ix,jx=np.where(np.all(lo[:,None,:]<=bh[None,:,:],axis=2)&np.all(bl[None,:,:]<=hi[:,None,:],axis=2));count+=len(ix)
    if not len(ix):continue
    yes=certified(corners[ix],mid[ix],b[jx],err);bad=np.where(~yes)[0];badcount+=len(bad)
    if len(bad):unresolved.append({'part':n,'neighbor':en,'yaw_interval':[ya,yb],'pitch_interval':[pa,pb],'error_bound_m':float(err),'pairs':len(bad),'examples':[[int(ix[k]),int(jx[k])] for k in bad[:8]]})
   tested+=count;rows.append({'part':n,'yaw':[ya,yb],'pitch':[pa,pb],'error_bound_m':float(err),'broad_pairs':count,'uncertified_pairs':badcount})
 print(n,'rows',len(rows),'uncertified',len(unresolved),flush=True)
# Exact all-pitch scalar extrema of every true optical vertex (yaw does not affect Z).
mins=[]
for n in P['body_ids']:
 for tri in G[n]:
  for x,y,z in tri:
   dy,dz=y-P['roots']['pitch'][1],z-P['roots']['pitch'][2];angles=[0.,math.radians(20)];base=math.atan2(-dy,dz)
   angles +=[base+k*math.pi for k in range(-2,3) if 0<base+k*math.pi<math.radians(20)]
   mins.append(min(P['roots']['pitch'][2]+dz*math.cos(a)-dy*math.sin(a) for a in angles))
out={'scope':'all moving actual candidate boundary triangles vs all actual1857 external meshes, full yaw/pitch rectangle covered; fixed objects use separate static checks','method':'for each5deg yaw x2.5deg pitch cell, convex hull of all vertex corner positions plus radius*angle^2/8 Euclidean interpolation-error ball; arbitrary separating-axis support extrema prove entire cell when separated. Unresolved is not collision or clearance.','interval_records':rows,'unresolved':unresolved,'cells_and_parts':len(rows),'candidate_triangle_pairs':tested,'max_envelope_error_m':max(r['error_bound_m'] for r in rows),'minimum_body_z_all_pitch':min(mins),'continuous_body_frame_gap':min(mins)-87.5,'continuous_body_yoke_gap':'X>=3m in shared yaw frame, pitch aboutX preservesX','continuous_frame_seat_gap':84.5-max(max(evalp(c['top_plane'],p) for p in c['polygon']) for c in S['cells']),'seconds':time.monotonic()-T,'limits':['surface certificate only; complete containment handled separately','applies to actual reopened support boundary, not future float32 mesh','joint contact regions and strength are separate','full scene includes actual current plus22 restored; no model changed']}
(RUN/'data/continuous_envelope_schema2.json').write_text(encode_json(out,indent=2));print(encode_json({k:v for k,v in out.items() if k not in ['interval_records','unresolved']},indent=2));print('uncertified groups',len(unresolved))
assert len(rows)==1090 and len(pitch_ids)==13, 'Actual motion coverage is incomplete'
assert not unresolved, 'Unresolved external motion intervals: stop, do not call them collision free'
