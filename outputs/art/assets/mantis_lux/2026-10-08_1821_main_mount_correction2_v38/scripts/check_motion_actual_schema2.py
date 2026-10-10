from strict_json_schema import encode_json
"""Compare actual evaluated parent matrices at117poses and full bounded joint motion."""
from actual_adapter import *
import numpy as np,itertools
rows=json.loads((RUN/'data/actual_pose_matrices_r3.json').read_text());checks=[];errors=[];maxerr=0
for row in rows:
 for n in owned:
  if F['current'][n]['type']!='MESH':continue
  local=np.asarray(F['current'][n]['local_vertices']);a=np.asarray(row['matrices'][n]);world=np.c_[local,np.ones(len(local))]@a.T
  fixed=F['current'][n]['parent']=='B14.laser.platform'
  expected=np.asarray(transform([[v] for v in F['current'][n]['vertices']],0 if fixed else row['yaw'],row['pitch'],n in pitch_ids)).reshape(-1,3)
  err=float(np.max(np.abs(world[:,:3]-expected)));maxerr=max(maxerr,err)
  if err>1e-4:errors.append({'object':n,'yaw':row['yaw'],'pitch':row['pitch'],'max_error':err})
# Independently prove scalar bounds for all vertex motion including13pitch children.
bounds={}
for n in sorted(owned):
 if F['current'][n]['type']!='MESH':continue
 v=np.asarray(F['current'][n]['vertices']);zs=[]
 for x,y,z in v:
  if n not in pitch_ids:zs.append(z);continue
  dy,dz=y+752,z-116;base=math.atan2(-dy,dz);aa=[0,math.radians(20)]+[base+k*math.pi for k in range(-2,3) if 0<base+k*math.pi<math.radians(20)]
  zs +=[116+dz*math.cos(a)-dy*math.sin(a) for a in aa]
 bounds[n]={'x':[float(v[:,0].min()),float(v[:,0].max())],'z_all_pitch':[min(zs),max(zs)]}
# Finite-region proof must still hold for every real vertex, not original dimensions.
license=json.loads((RUN/'data/internal_joint_scope.json').read_text());region_checks=[]
for region in license['licenses']:
 a,b=region['pair'];side=region['side'];ref=region['raw_reference']['object'];v=np.asarray(F['current'][ref]['vertices']);bv=np.asarray(F['current'][b if ref==a else a]['vertices']);delta=np.asarray(P['shaft_delta_from_B24']);src=np.asarray(D['source'][ref]['vertices']);rigid=float(np.max(np.abs(v-src-delta)));x=np.sort(bv[:,0]*side);interval=region['signed_x_interval'];rr=np.linalg.norm(v[:,1:]-[-752,116],axis=1);radial_rep=max(0,float(rr.max())-region['radial_region']['outer_radius']);x_inter=[max(float((v[:,0]*side).min()),float(x.min())),min(float((v[:,0]*side).max()),float(x.max()))];xrep=max(0,interval[0]-x_inter[0],x_inter[1]-interval[1]);ok=rigid<=1e-4 and radial_rep<=1e-4 and xrep<=1e-4
 r={'pair':[a,b],'frozen_joint_rigid_max_error':rigid,'radial_representation_error':radial_rep,'intersection_X_bounds':x_inter,'X_region_representation_error':xrep,'passed':ok,'proof':'Every intersection surface/volume is a subset of the frozen connector solid and of the other part X bound; common yaw preserves classification, pitch preserves X and connector radial bound. Exact mesh reference, not whole-object name, defines the mask.'};region_checks.append(r)
 if not ok:errors.append(r)
# All previously classified231 pair bounds are rechecked against actual scalar
# extrema. Interface pairs are separately measured in interfaces_actual_schema2.json.
for p in license['pair_proofs']:
 a,b=p['pair'];kind=p.get('kind');r={'pair':[a,b],'kind':kind,'passed':True}
 if kind=='disjoint_solid_bounds':
  axis='x' if p['axis'].startswith('X') else 'z_all_pitch';aa,bb=bounds[a][axis],bounds[b][axis];r['gap']=max(aa[0]-bb[1],bb[0]-aa[1]);r['passed']=r['gap']>0
 elif kind=='disjoint_same_rigid_frame':
  av=np.asarray(F['current'][a]['vertices']);bv=np.asarray(F['current'][b]['vertices']);r['gap']=float(np.maximum(av.min(axis=0)-bv.max(axis=0),bv.min(axis=0)-av.max(axis=0)).max());r['passed']=r['gap']>0 and a in pitch_ids and b in pitch_ids
 elif kind=='disjoint_full_radial_volumes':
  shaft=a if 'trunnion' in a else b;trim=b if shaft==a else a;sv=np.asarray(F['current'][shaft]['vertices']);tv=np.asarray(F['current'][trim]['vertices']);r['gap']=float(np.linalg.norm(tv[:,1:]-[-752,116],axis=1).min()*math.cos(math.pi/64)-np.linalg.norm(sv[:,1:]-[-752,116],axis=1).max());r['passed']=r['gap']>0
 elif kind=='finite_internal_joint':r['passed']=all(q['passed'] for q in region_checks if set(q['pair'])==set(p['pair']))
 elif kind=='declared_boundary_interface':r['status']='requires independent actual area/interior complement check'
 elif kind=='protected_internal_relation':r['status']='requires raw source-body exact preservation from reopening report'
 else:r['passed']=False
 checks.append(r)
 if not r['passed']:errors.append(r)
out={'actual_pose_count':len(rows),'pitch_children':sorted(pitch_ids),'vertex_matrix_comparisons_max_error_m':maxerr,'continuous_actual_bounds':bounds,'finite_joint_regions':region_checks,'all231_pair_bounds':checks,'errors':errors,'limits':['Actual disjoint/full-volume bounds sufficient, intended contact area/source/self-topology checked separately','No outer source or neighbor exemption; external continuous proof separate']};(RUN/'data/motion_internal_actual_schema2.json').write_text(encode_json(out,indent=2));print('poses',len(rows),'maxmatrixerror',maxerr,'regions',len(region_checks),'pairs',len(checks),'errors',len(errors));assert not errors,'Actual motion/joint proof failed'
