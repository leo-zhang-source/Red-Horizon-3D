import sys,json,math
sys.dont_write_bytecode=True
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
pts=[]
for yaw in range(-25,26,5):
 a=math.radians(yaw)
 for i in range(64):
  x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64);pts.append((x*math.cos(a)-y*math.sin(a),-789+x*math.sin(a)+y*math.cos(a)))
def hull(points):
 p=sorted(set(points));lo=[];hi=[]
 for q in p:
  while len(lo)>=2 and M.cross(lo[-2],lo[-1],q)<=0:lo.pop()
  lo.append(q)
 for q in reversed(p):
  while len(hi)>=2 and M.cross(hi[-2],hi[-1],q)<=0:hi.pop()
  hi.append(q)
 return lo[:-1]+hi[:-1]
p=hull(pts);err=64*math.radians(5)**2/8;lines=[]
for a,b in zip(p,p[1:]+p[:1]):
 dx,dy=b[0]-a[0],b[1]-a[1];lines.append([-dy,dx,dy*a[0]-dx*a[1]+err*math.hypot(dx,dy)])
outer=[]
for a,b in zip(lines[-1:]+lines[:-1],lines):
 det=a[0]*b[1]-b[0]*a[1];outer.append([(a[1]*b[2]-b[1]*a[2])/det,(b[0]*a[2]-a[0]*b[2])/det])
q=M.analyze('whole continuous frame conservative XY envelope',outer)
# Exact yaw extrema of every ellipse polygon vertex: max y from endpoint or critical phase.
ys=[];xs=[]
for i in range(64):
 x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64);angles=[math.radians(-25),math.radians(25)];base=math.atan2(x,y)
 angles +=[base+k*math.pi for k in range(-2,3) if math.radians(-25)<=base+k*math.pi<=math.radians(25)]
 for a in angles:ys.append(-789+x*math.sin(a)+y*math.cos(a));xs.append(x*math.cos(a)-y*math.sin(a))
result={'convex_envelope_error_bound_m':err,'envelope':q,'continuous_frame_lower_z':84.5,'maximum_actual_source_under_envelope':q['source_z_range'][1],'whole_interval_frame_source_gap_lower_bound':84.5-q['source_z_range'][1],'exact_frame_y_extrema': [min(ys),max(ys)],'nominal_central_source_tail_boundary_y':-825,'upper_frame_projects_beyond_central_tail_m':max(0,-825-min(ys)),'envelope_projection_outside_source_area':q['missing_area_m2'],'fixed_seat_or_foundation_missing_domain':0,'interpretation':'This is the upper rotating frame, not a support foot. Its full continuous projection can overhang central stern by stated amount; no original deck invented there. If P/A interprets no stern overhang to include this upper frame, chosen structure conflicts; simple necessary forward shift equals overhang (before rechecking all other constraints), not applied.','resolves':'20 conservative plane-extrapolation source exclusion flags for frame via full actual-domain highest-source clipping','limits':['XY envelope deliberately conservative; missing area is upper bound for overhang area, exactYextent calculated separately','no pose/source/model parameter changed']}
(RUN/'data/frame_source_envelope.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='envelope'},indent=2));assert result['whole_interval_frame_source_gap_lower_bound']>0
