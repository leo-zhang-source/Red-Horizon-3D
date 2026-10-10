"""Exhaustive actual-triangle pair check, independent of BVH self-overlap behavior."""
from pathlib import Path
import json,hashlib,time,itertools
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;T=time.monotonic()
raw=R/'data/check_t0.json';d=json.loads(raw.read_text());g=d['actual_target_geometry'];v=np.array(g['vertices'],dtype=np.float64);tri=np.array([t['v'] for t in g['triangles']]);xyz=v[tri];lo=xyz.min(axis=1);hi=xyz.max(axis=1);norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
eps=1e-7;area_eps=1e-8
cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def signed_area(p):return sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2 if len(p)>2 else 0
def ccw(p):return p if signed_area(p)>=0 else list(reversed(p))
def clip(p,bound):
 for a,b in zip(bound,bound[1:]+bound[:1]):
  old=p;p=[]
  if not old:break
  for s,e in zip(old,old[1:]+old[:1]):
   ds=cross(a,b,s);de=cross(a,b,e);si=ds>=-1e-12;ei=de>=-1e-12
   if si!=ei:
    t=ds/(ds-de);p.append([s[k]+t*(e[k]-s[k]) for k in range(2)])
   if ei:p.append(e)
 return p
def segment_hit(x,y,t):
 direction=y-x;e1=t[1]-t[0];e2=t[2]-t[0];h=np.cross(direction,e2);det=np.dot(e1,h)
 if abs(det)<1e-12:return None
 inv=1/det;s=x-t[0];u=inv*np.dot(s,h)
 if u< -1e-9 or u>1+1e-9:return None
 q=np.cross(s,e1);w=inv*np.dot(direction,q)
 if w< -1e-9 or u+w>1+1e-9:return None
 alpha=inv*np.dot(e2,q)
 return x+alpha*direction if -1e-9<=alpha<=1+1e-9 else None
def benign_shared(q,shared):
 if any(np.linalg.norm(q-v[k])<=eps for k in shared):return True
 if len(shared)>=2:
  for ia,ib in itertools.combinations(shared,2):
   direction=v[ib]-v[ia];den=np.dot(direction,direction)
   if den==0:continue
   t=np.dot(q-v[ia],direction)/den
   if -1e-9<=t<=1+1e-9 and np.linalg.norm(q-(v[ia]+t*direction))<=eps:return True
 return False
potential=[];unexpected=[];coplanar_count=0;noncoplanar_count=0;shared_allowed=0
for a in range(len(tri)):
 for b in range(a):
  if np.any(hi[a]<lo[b]-eps) or np.any(hi[b]<lo[a]-eps):continue
  potential.append([b,a]);shared=set(map(int,tri[a]))&set(map(int,tri[b]));pa=xyz[a];pb=xyz[b]
  sameplane=np.linalg.norm(np.cross(norm[a],norm[b]))<1e-8 and np.max(np.abs((pb-pa[0])@norm[a]))<=eps
  if sameplane:
   coplanar_count+=1;drop=int(np.argmax(np.abs(norm[a])));axes=[k for k in range(3) if k!=drop];aa=ccw([[float(p[k]) for k in axes] for p in pa]);bb=ccw([[float(p[k]) for k in axes] for p in pb]);poly=clip(aa,bb);overlap=abs(signed_area(poly))
   if overlap>area_eps:unexpected.append({'triangles':[b,a],'kind':'coplanar_positive_area','area':overlap,'projected_intersection':poly})
  else:
   noncoplanar_count+=1
   for edges,face in [(pa,pb),(pb,pa)]:
    for j in range(3):
     q=segment_hit(edges[j],edges[(j+1)%3],face)
     if q is None:continue
     if benign_shared(q,shared):shared_allowed+=1;continue
     unexpected.append({'triangles':[b,a],'kind':'non_shared_segment_hit','point':list(q),'shared_vertex_ids':sorted(shared)})
result={'candidate_sha256':d['candidate_sha256'],'source_check_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'actual_triangles':len(tri),'all_unordered_pairs':len(tri)*(len(tri)-1)//2,'aabb_candidate_pairs':len(potential),'coplanar_pairs_examined':coplanar_count,'noncoplanar_pairs_examined':noncoplanar_count,'allowed_shared_vertex_edge_hits':shared_allowed,'unexpected_intersections':unexpected,'passed':not unexpected,'spatial_precision_m':eps,'area_precision_m2':area_eps,'candidate_pairs':potential,'seconds':time.monotonic()-T,'original_limitation':'Original Blender BVH self-overlap returned0pairs; original report retained and not sufficient by itself. This explicitly enumerates every unordered pair of actual reopened triangles.','model_changed':False}
(R/'data/all_triangle_pairs_t0.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:x for k,x in result.items() if k not in ['candidate_pairs','unexpected_intersections']}));assert not unexpected,unexpected[:5]
