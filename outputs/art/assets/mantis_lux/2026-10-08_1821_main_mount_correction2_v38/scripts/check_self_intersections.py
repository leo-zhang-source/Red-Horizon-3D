"""Independent all-support self intersections on reopened actual triangles."""
from pathlib import Path
import sys,json,time,itertools,hashlib
sys.dont_write_bytecode=True
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/scripts'))
from decimal_predicates import V,localcontext,triangle_intersection,distance_common,EPS
D=json.loads((RUN/'data/actual_geometry_r3.json').read_text());dispatch=json.loads((RUN/'data/dispatch.json').read_text());M=json.loads((ROOT/dispatch['module_manifest']['path']).read_text());rows=[];bad=[];T=time.monotonic()
for n in M['support_geometry_ids']:
 d=D['candidate'][n];idx=np.asarray(d['triangles']);vs=np.asarray(d['vertices']);ts=vs[idx];lo=ts.min(axis=1);hi=ts.max(axis=1);ii,jj=np.where(np.triu(np.all(lo[:,None,:]<=hi[None,:,:]+1e-8,axis=2)&np.all(lo[None,:,:]<=hi[:,None,:]+1e-8,axis=2),1));legal=empty=0;issues=[]
 with localcontext() as ctx:
  ctx.prec=80;dv=[V(p) for p in d['vertices']];dt=[tuple(dv[i] for i in t) for t in d['triangles']]
  for i,j in zip(ii,jj):
   points,co,area,_,_=triangle_intersection(dt[i],dt[j]);common=set(d['triangles'][i])&set(d['triangles'][j]);shared=[dv[k] for k in common];dist=[distance_common(p,shared) for p in points]
   if area>EPS or any(x is None or x>EPS for x in dist):issues.append({'triangles':[int(i),int(j)],'shared':sorted(common),'intersection_points':[[str(x) for x in p] for p in points],'area':str(area)})
   elif points:legal+=1
   else:empty+=1
 row={'object':n,'triangles':len(ts),'aabb_pairs':len(ii),'legal_shared_boundary':legal,'disjoint':empty,'illegal':issues};rows.append(row)
 if issues:bad.append(row)
 print(n,'pairs',len(ii),'illegal',len(issues),flush=True)
 if issues:break
out={'method':'independent all-pair AABBs then Decimal80 exact-float triangle intersections; shared topology not exempted until intersection proven confined to shared points/edge','rows':rows,'failed_objects':len(bad),'all13_checked':len(rows)==13,'seconds':time.monotonic()-T};(RUN/'data/self_intersections.json').write_text(json.dumps(out,indent=2));print('seconds',out['seconds']);assert not bad and len(rows)==13,'Self intersection failed: freeze and stop'
