"""Exact rational actual horizontal contact areas at B42's13yaw/zero-pitch poses."""
from actual_adapter import *
from exact_source_math import *
import time
T=time.monotonic();rows=[];failures=[]
from exact_interfaces import horizontal,contact
def check(label,got,want,pose=None):
 expected=Q(str(want));ok=abs(got-expected)<=expected/100
 r={'interface':label,'pose':pose,'area_exact':str(got),'area_m2':float(got),'expected_m2':want,'relative_error':float(abs(got-expected)/expected),'passed':ok};rows.append(r)
 if not ok:failures.append(r)
neutral=F['current'];count=0
for row in POSES:
 if row['pitch']!=0:continue
 pose=pose_data(row);cur={n:actual_pose_mesh(d) for n,d in pose['objects'].items() if d['type']=='MESH'};ya=row['yaw'];count+=1
 def hp(n,z,up):return horizontal(cur[n],z,up)
 if ya==0:
  direct=contact(hp('B14.laser.fitted_plinth',80.5,True),hp('B14.laser.foundation',80.5,False));bottom_area=sum(signed(p) for p in hp('B14.laser.foundation',80.5,False))
  check('foundation lower complete area',bottom_area,3450.203340,ya)
  check('seat-foundation direct support',direct,2056.8401343515634,ya)
  check('foundation direct contact fraction',direct/bottom_area,0.5961504,ya)
  check('foundation real cantilever fraction',1-direct/bottom_area,0.4038496,ya)
  check('foundation-bearing',contact(hp('B14.laser.foundation',83,True),hp('B14.laser.bearing',83,False)),3227.50839677,ya)
  check('slot bottom',contact(hp('B14.laser.bearing',84,True),hp('B14.laser.bearing_inlay',84,False)),426.5705947,ya)
 frame=hp('B21.laser.support.yaw_bridge',84.5,False);ti=contact(hp('B14.laser.bearing',84.5,True),frame);cu=contact(hp('B14.laser.bearing_inlay',84.5,True),frame)
 check('bearing-frame total',ti+cu,3094.70414954,ya);check('titanium-frame',ti,2776.02832137,ya);check('bronze-frame',cu,318.67582817,ya)
 if ya==0:check('neutral titanium',ti,2776.042348873151,ya);check('neutral bronze',cu,318.6697446132903,ya)
 for s in [-1,1]:check('yoke foot '+str(s),contact(hp('B21.laser.support.yaw_bridge',87.5,True),hp('B14.laser.yoke.'+str(s),87.5,False)),240.,ya)
 print('yaw',ya,'interfaces',len(rows),'failed',len(failures),flush=True)
 if failures:break
source=json.loads((RUN/'data/exact_source_coverage.json').read_text());assert not source['failures']
out={'checks':rows,'failures':failures,'yaw_positions_checked':count,'method':'Exact Fraction actual B42 world vertices; exact horizontal plane identity, signed orientation and convex triangle intersections; no Z tolerance or ideal transforms','seconds':time.monotonic()-T,'limits':['Area checks only; finite joint/contact mask and exposed copper/titanium duplicate/crossing checks are stage5 requirements','No total-area replacement for component/pose tests','Full source and actual stack from stage1, no structural stress certification']}
(RUN/'data/interfaces.json').write_text(json.dumps(out,indent=2));assert not failures and count==13
