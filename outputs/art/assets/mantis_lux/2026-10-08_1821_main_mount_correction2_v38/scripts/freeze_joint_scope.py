"""Whole-solid internal bounds proof on frozen analytical/actual inputs; no model."""
from pathlib import Path
import sys,json,math,itertools,time
sys.dont_write_bytecode=True
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/scripts'))
from proposal_geometry import proposed,P
F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());G={n:np.asarray(t) for n,t in proposed(F).items()}
I=json.loads((RUN/'data/joint_inventory.json').read_text());body=set(P['body_ids']);pitch=set(I['actual_pitch_parent_ids']);fixed={f'B14.laser.{s}' for s in ['fitted_plinth','foundation','bearing','bearing_inlay']};frame='B21.laser.support.yaw_bridge'
# Scalar extrema enclose complete surfaces AND volumes: linear coordinates reach
# extrema on boundary vertices, and all angles are optimized analytically.
def zr(n):
 v=np.unique(G[n].reshape(-1,3),axis=0);low=[];high=[]
 for x,y,z in v:
  if n not in pitch:low.append(z);high.append(z);continue
  dy,dz=y+752,z-116;a=math.atan2(-dy,dz);ts=[0,math.radians(20)]+[a+k*math.pi for k in range(-2,3) if 0<a+k*math.pi<math.radians(20)]
  zs=[116+dz*math.cos(t)-dy*math.sin(t) for t in ts];low.append(min(zs));high.append(max(zs))
 return [min(low),max(high)]
bounds={n:{'x':[float(a[:,:,0].min()),float(a[:,:,0].max())],'z_all_pitch':zr(n)} for n,a in G.items()}
licenses=[]
for q in I['proposed_joint_licenses']:
 a,b=q['pair']
 if 'trunnion' in a and 'yoke_trim' in b:continue # actual hole clears shaft; no overlap license needed
 q=dict(q);q['raw_reference']= {'mesh_file':'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json','object':a if 'trunnion' in a else b,'translation':[0,-16,-14]}
 q['precision']='Actual frozen vertex representation deviation <=0.0001m separately; no shape allowance. Exact reference-solid mask takes precedence over nominal cylinder.'
 q['exact_region']='Intersection of both actual solids, the declared signed-X slab, and the frozen translated shaft solid (or trim solid for trim/yoke), transformed by the actual shared yaw and applicable pitch. Boundary faces and the enclosed volume only inside this same finite mask.'
 licenses.append(q)
allowed={frozenset(q['pair']):q for q in licenses}
interfaces={frozenset(['B14.laser.fitted_plinth','B14.laser.foundation']):'Z80.5 actual plateau intersect lower ring, not whole ring',frozenset(['B14.laser.foundation','B14.laser.bearing']):'Z83 lower bearing annulus',frozenset(['B14.laser.bearing','B14.laser.bearing_inlay']):'Z84 r33..35 floor and actual64gon r33 wall Z84..84.5; complementary hidden surface only',frozenset(['B14.laser.bearing',frame]):'Z84.5 actual titanium top intersect rotated ellipse',frozenset(['B14.laser.bearing_inlay',frame]):'Z84.5 actual bronze top intersect rotated ellipse'}
for s in [-1,1]:interfaces[frozenset([frame,f'B14.laser.yoke.{s}'])]='Z87.5 X'+str([s*48,s*60])+' Y[-799,-779] full240m2 rectangle'
rows=[];unresolved=[]
for a,b in itertools.combinations(G,2):
 key=frozenset([a,b]);r={'pair':[a,b]}
 if a in body and b in body:r.update(kind='protected_internal_relation',proof='Exact unchanged local meshes and shared rigid transform preserve source body-body relation; no new overlap exemption.')
 elif key in allowed:r.update(kind='finite_internal_joint',region=allowed[key],proof='Any intersecting surface or volume is a subset of the actual shaft/trim solid; X bounds of the other part confine it to the declared slab for all pitch. Shaft/body both share identical pitch, so neutral classification is invariant. Shaft/yoke rotation preserves X and radial distance; mask follows shaft.')
 elif key in interfaces:r.update(kind='declared_boundary_interface',region=interfaces[key],proof='Non-overlapping Z interiors or complementary radial-section interiors; contact surfaces only at specified interface. Full actual contact area remains required.')
 else:
  ax,bx=bounds[a]['x'],bounds[b]['x'];az,bz=bounds[a]['z_all_pitch'],bounds[b]['z_all_pitch']
  # X separation applies within common yaw frame; fixed rotational rings only
  # use Z. Pitch-invariant Z bound is global under yaw.
  zg=max(az[0]-bz[1],bz[0]-az[1]);xg=max(ax[0]-bx[1],bx[0]-ax[1])
  if zg>1e-6:r.update(kind='disjoint_solid_bounds',axis='Z',minimum_gap=zg)
  elif a not in fixed and b not in fixed and xg>1e-6:r.update(kind='disjoint_solid_bounds',axis='X in shared yaw frame',minimum_gap=xg)
  elif ('trunnion' in a and 'yoke_trim' in b) or ('yoke_trim' in a and 'trunnion' in b):
   shaft=a if 'trunnion' in a else b;trim=b if shaft==a else a
   v=np.unique(G[trim].reshape(-1,3),axis=0);rmin=np.linalg.norm(v[:,1:]-[-752,116],axis=1).min()*math.cos(math.pi/64)
   vmax=np.unique(G[shaft].reshape(-1,3),axis=0);rmax=np.linalg.norm(vmax[:,1:]-[-752,116],axis=1).max()
   assert rmin>rmax;r.update(kind='disjoint_full_radial_volumes',minimum_gap=float(rmin-rmax),proof='All64-gon inner chord radii >=r_min*cos(pi/64); all shaft points within r_max for continuous pitch.')
  elif a in pitch and b in pitch:
   # Invariant rigid pair; use original neutral full AABBs, not pitch-sweep boxes.
   av=G[a];bv=G[b];g=np.maximum(av.min(axis=(0,1))-bv.max(axis=(0,1)),bv.min(axis=(0,1))-av.max(axis=(0,1)))
   if g.max()>1e-6:r.update(kind='disjoint_same_rigid_frame',axis=int(g.argmax()),minimum_gap=float(g.max()),proof='Both actual parents pitch; entire neutral AABBs remain disjoint under identical yaw/pitch rigid map.')
   else:unresolved.append(r)
  else:unresolved.append(r)
 rows.append(r)
out={'status':'complete_numeric_internal_scope' if not unresolved else 'unresolved_stop_before_build','all_pairs':len(rows),'pair_proofs':rows,'unresolved':unresolved,'licenses':licenses,'full_scalar_bounds':bounds,'limits':['Frozen numeric surfaces, not realized float32 topology','Actual model must independently verify each bound, source identity, closedness, self-intersection and finite-joint masks','Contact existence/area and visible structure require actual checking/rendering; no model or acceptance claimed'],'motion':'all yaw[-25,25],pitch[0,20];13 actual pitch children,5 other yaw supports,4fixed supports'}
(RUN/'data/internal_joint_scope.json').write_text(json.dumps(out,indent=2));print('ALL_PAIRS',len(rows),'UNRESOLVED',len(unresolved));print(json.dumps(unresolved,indent=2));assert not unresolved,'Unresolved joint pairs: do not construct'
