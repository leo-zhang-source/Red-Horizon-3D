from strict_json_schema import encode_json
"""Actual horizontal contact intersections and full lower source-domain checks."""
from actual_adapter import *
import numpy as np,time
T=time.monotonic();G=proposed(F);rows=[];bad=[]
def clip(p,q):
 for a,b in zip(q,q[1:]+q[:1]):
  side=lambda x:(b[0]-a[0])*(x[1]-a[1])-(b[1]-a[1])*(x[0]-a[0]);out=[]
  for u,v in zip(p,p[1:]+p[:1]):
   du,dv=side(u),side(v)
   if du>=0:out.append(u)
   if (du<0)!=(dv<0):out.append([u[k]+(v[k]-u[k])*du/(du-dv) for k in [0,1]])
  p=out
  if not p:break
 return p
area=lambda p:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
signed=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
def ccw(p):return p if signed(p)>=0 else list(reversed(p))
def horizontal(n,z,up,yaw=0):
 ts=transform(G[n],yaw);polys=[]
 for t in ts:
  a=np.array(t);normal=np.cross(a[1]-a[0],a[2]-a[0])
  if max(abs(p[2]-z) for p in t)<1e-4 and normal[2]*(1 if up else -1)>0:polys.append(ccw([p[:2] for p in t]))
 return polys

def intersection(a,b):
 total=0
 for p in a:
  lo=np.min(p,axis=0);hi=np.max(p,axis=0)
  for q in b:
   if np.any(np.max(q,axis=0)<lo) or np.any(np.min(q,axis=0)>hi):continue
   cut=clip(p,q)
   if len(cut)>=3:total+=area(cut)
 return total

def check(label,got,want):
 r={'interface':label,'actual_area':got,'reference_area':want,'relative_difference':abs(got-want)/want,'passed':abs(got-want)<=.01*want};rows.append(r)
 if not r['passed']:bad.append(r)
check('seat-foundation actual support',intersection(horizontal('B14.laser.fitted_plinth',80.5,True),horizontal('B14.laser.foundation',80.5,False)),2056.8401343515634)
check('foundation-bearing',intersection(horizontal('B14.laser.foundation',83,True),horizontal('B14.laser.bearing',83,False)),3227.50839677)
check('slot bottom',intersection(horizontal('B14.laser.bearing',84,True),horizontal('B14.laser.bearing_inlay',84,False)),426.5705947)
ref=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/interface_preflight.json').read_text())
# Exact actual intersections are measured per pose. Frozen minimum/maximum bound
# independently constrains each, and neutral split is checked explicitly.
for yaw in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 frame=horizontal('B21.laser.support.yaw_bridge',84.5,False,yaw);ti=intersection(horizontal('B14.laser.bearing',84.5,True),frame);cu=intersection(horizontal('B14.laser.bearing_inlay',84.5,True),frame)
 check('bearing-frame total yaw='+str(yaw),ti+cu,3094.70414954)
 check('titanium-frame yaw='+str(yaw),ti,2776.02832137);check('bronze-frame yaw='+str(yaw),cu,318.67582817)
 if yaw==0:check('neutral titanium',ti,2776.042348873151);check('neutral bronze',cu,318.6697446132903)
 for s in [-1,1]:check('yoke foot '+str(s)+' yaw='+str(yaw),intersection(horizontal('B21.laser.support.yaw_bridge',87.5,True,yaw),horizontal('B14.laser.yoke.'+str(s),87.5,False,yaw)),240.)
# Complete fixed-foot/source/boundary/thickness evidence comes from independent
# exact rational clipping, never the former rounded representative-point helper.
exact=json.loads((RUN/'data/exact_source_coverage_schema2.json').read_text())
if exact['failures']:bad.append({'exact_source_coverage_failures':exact['failures']})
out={'contacts':rows,'source_evidence':'data/exact_source_coverage_schema2.json','failed':bad,'seconds':time.monotonic()-T,'limitations':['Actual area intersections checked at13yaw; continuous finite joints and full external envelope separate','Direct contact fraction is not whole-ring support or stress certification']};(RUN/'data/interfaces_actual_schema2.json').write_text(encode_json(out,indent=2));print('contacts',len(rows),'failed',len(bad),'seconds',out['seconds']);assert not bad,'Actual interface/source check failed; preserve candidate'
