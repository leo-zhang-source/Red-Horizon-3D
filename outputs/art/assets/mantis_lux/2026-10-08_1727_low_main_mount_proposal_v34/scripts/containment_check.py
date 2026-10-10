"""Neutral two-way vertex/component containment; continuous surface certificate makes classifications invariant where closed."""
import sys,json,math,time,collections
sys.dont_write_bytecode=True
import numpy as np
from proposal_geometry import *
T=time.monotonic();F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());G={n:np.asarray(t) for n,t in proposed(F).items()};owned=set(json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json').read_text())['objects']);ext={n:d for n,d in F['current'].items() if n not in owned and d['type']=='MESH'};ext.update(F['restored'])
def inside(points,tris):
 a=tris[:,0];e1=tris[:,1]-a;e2=tris[:,2]-a;allvotes=[]
 for raw in [[1,.371,.529],[.283,1,.617],[.419,.237,1]]:
  dire=np.asarray(raw);dire/=np.linalg.norm(dire);h=np.cross(dire,e2);det=(e1*h).sum(axis=1);valid=np.abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);votes=[]
  for point in points:
   s=point-a;u=(s*h).sum(axis=1)*inv;q=np.cross(s,e1);v=(q*dire).sum(axis=1)*inv;t=(q*e2).sum(axis=1)*inv;ts=np.sort(t[valid&(u>=-1e-10)&(v>=-1e-10)&(u+v<=1+1e-10)&(t>1e-7)]);unique=ts[np.r_[True,np.diff(ts)>1e-7]] if len(ts) else ts;votes.append(len(unique)%2==1)
  allvotes.append(votes)
 return np.asarray(allvotes).T

def closed(d):
 c=collections.Counter(tuple(sorted((a,b))) for f in d['triangles'] for a,b in zip(f,f[1:]+f[:1]));return all(v==2 for v in c.values()),sum(v!=2 for v in c.values())
# Independent parity controls.
box=np.asarray([[[0,0,0],[1,0,0],[1,1,0]],[[0,0,0],[1,1,0],[0,1,0]],[[0,0,1],[1,1,1],[1,0,1]],[[0,0,1],[0,1,1],[1,1,1]],[[0,0,0],[0,0,1],[1,0,1]],[[0,0,0],[1,0,1],[1,0,0]],[[0,1,0],[1,1,1],[0,1,1]],[[0,1,0],[1,1,0],[1,1,1]],[[0,0,0],[0,1,1],[0,0,1]],[[0,0,0],[0,1,0],[0,1,1]],[[1,0,0],[1,0,1],[1,1,1]],[[1,0,0],[1,1,1],[1,1,0]]],dtype=float)
assert inside(np.asarray([[.5,.5,.5],[2,2,2]]),box).tolist()==[[True]*3,[False]*3]
rows=[];hits=[];ambiguous=[];open_records=[]
for en,d in ext.items():
 if d['type']!='MESH':continue
 b=np.asarray(mesh_tri(d));bv=np.asarray(d['vertices']);blo,bhi=b.min(axis=(0,1)),b.max(axis=(0,1));isclosed,badedges=closed(d)
 for n,a in G.items():
  av=np.unique(a.reshape(-1,3),axis=0);alo,ahi=av.min(axis=0),av.max(axis=0)
  if np.any(ahi<blo) or np.any(bhi<alo):continue
  subsets=[('protected_vertices_inside_proposal',bv[np.all(bv>=alo-1e-7,axis=1)&np.all(bv<=ahi+1e-7,axis=1)],a,True),('proposal_vertices_inside_protected',av[np.all(av>=blo-1e-7,axis=1)&np.all(av<=bhi+1e-7,axis=1)],b,isclosed)]
  for direction,pts,tris,volume_closed in subsets:
   if not len(pts):continue
   vote=inside(pts,tris);positive=np.where(vote.all(axis=1))[0];uncertain=np.where(vote.any(axis=1)&~vote.all(axis=1))[0]
   row={'proposal':n,'neighbor':en,'direction':direction,'points_tested':len(pts),'inside_three_directions':len(positive),'mixed_direction_votes':len(uncertain),'protected_topology_closed':isclosed,'protected_bad_edge_count':badedges};rows.append(row)
   if len(positive):hits.append(dict(row,examples=[pts[i].tolist() for i in positive[:8]]))
   if len(uncertain):ambiguous.append(dict(row,examples=[pts[i].tolist() for i in uncertain[:8]]))
   if not volume_closed:open_records.append(row)
out={'scope':'all exact neutral proposal/external vertex sets within mutual AABBs, both directions; actual full mesh triangles for ray tests','controls':'unit box inside/outside three generic directions passed','rows':rows,'hits':hits,'ambiguous':ambiguous,'open_target_records':open_records,'total_points':sum(r['points_tested'] for r in rows),'seconds':time.monotonic()-T,'limits':['vertex/component classification plus no surface crossing rules out complete containment for closed connected pieces; no volume claim for open/invalid protected topology','continuous external no-crossing envelope is independent supporting evidence for invariance through motion','analytic support boundaries are not realized mesh topology; actual Blender still requires closedness/self-intersection and exact contact checks','joint containment is intentional only in explicit finite shaft/collar/yoke contact zones and separately specified']}
(RUN/'data/containment_check.json').write_text(json.dumps(out,indent=2));print('records',len(rows),'points',out['total_points'],'hits',len(hits),'ambiguous',len(ambiguous),'open-target records',len(open_records),'seconds',out['seconds']);print(json.dumps(hits[:4]+ambiguous[:4],indent=2))
