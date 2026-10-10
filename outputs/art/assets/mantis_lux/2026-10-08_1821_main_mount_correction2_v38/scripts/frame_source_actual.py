"""Actual frame corner extrema and full conservative XY roof envelope."""
from actual_adapter import *
import actual_deck_math as M
import numpy as np
v=np.asarray(F['current']['B21.laser.support.yaw_bridge']['vertices']);pts=[];ys=[]
for yaw in range(-25,26,5):
 for q in transform([[p] for p in v],yaw):pts.append(tuple(q[0][:2]))
def hull(p):
 p=sorted(set(p));lo=[];hi=[]
 for q in p:
  while len(lo)>=2 and M.cross(lo[-2],lo[-1],q)<=0:lo.pop()
  lo.append(q)
 for q in reversed(p):
  while len(hi)>=2 and M.cross(hi[-2],hi[-1],q)<=0:hi.pop()
  hi.append(q)
 return lo[:-1]+hi[:-1]
p=hull(pts);rad=float(np.linalg.norm(v[:,:2]-[0,-789],axis=1).max());err=rad*math.radians(5)**2/8+.0001;lines=[]
for a,b in zip(p,p[1:]+p[:1]):
 dx,dy=b[0]-a[0],b[1]-a[1];lines.append([-dy,dx,dy*a[0]-dx*a[1]+err*math.hypot(dx,dy)])
outer=[]
for a,b in zip(lines[-1:]+lines[:-1],lines):
 det=a[0]*b[1]-b[0]*a[1];outer.append([(a[1]*b[2]-b[1]*a[2])/det,(b[0]*a[2]-a[0]*b[2])/det])
q=M.analyze('actual candidate continuous frame conservative XY envelope',outer)
for x,y,z in v:
 y+=789;base=math.atan2(x,y);aa=[math.radians(-25),math.radians(25)]+[base+k*math.pi for k in range(-2,3) if math.radians(-25)<=base+k*math.pi<=math.radians(25)]
 for a in aa:ys.append(-789+x*math.sin(a)+y*math.cos(a))
source_max=q['source_z_range'][1];gap=float(v[:,2].min())-source_max;actual_min=min(ys);allowed=-828.632923505
out={'actual_frame_y_extrema':[min(ys),max(ys)],'nominal_A_allowed_minY':allowed,'representation_difference_m':actual_min-allowed,'max_domain_source_z':source_max,'actual_frame_bottom_z':float(v[:,2].min()),'full_continuous_roof_gap':gap,'envelope_error_m':err,'source_envelope_analysis':q,'resolves':'Only frame source-exclusion conservative plane-extension flags; actual occupied source domains enumerated','limitations':['Conservative XY envelope missing area is not exact overhang area','1e-4 numerical representation tolerance kept separate from A shape allowance','Source original remains open; proof uses actual source occupied-below-roof exclusion']};(RUN/'data/frame_source_actual.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items() if k!='source_envelope_analysis'});assert abs(actual_min-allowed)<=1e-4 and gap>0
