from strict_json_schema import encode_json
"""Conservative actual moving-frame domain enclosure and exact all-source upper bound."""
from actual_adapter import *
from exact_source_math import *
import numpy as np
v=np.asarray(F['current']['B21.laser.support.yaw_bridge']['vertices']);points=[];ys=[]
for yaw in range(-25,26,5):points.extend(np.asarray(transform([[p] for p in v],yaw)).reshape(-1,3))
points=np.asarray(points);radius=float(np.linalg.norm(v[:,:2]-[0,-789],axis=1).max());err=radius*math.radians(5)**2/8+.0001;lo=points.min(axis=0)-err;hi=points.max(axis=0)+err
# Deliberate safe rectangular superset. Empty portions outside source are the
# A-approved free span, not fictitious support or a failed fixed-foot criterion.
rect=[(Q(-65),Q(-829)),(Q(65),Q(-829)),(Q(65),Q(-749)),(Q(-65),Q(-749))];assert lo[0]>-65 and hi[0]<65 and lo[1]>-829 and hi[1]<-749
source_rows=[];maximum=None
for s in source_records(D['source_deck']):
 if not overlap(bounds(rect),s['box']):continue
 values=[]
 if s['plane'] is not None:
  cut=clip(s['poly'],rect);values=[value(s['plane'],p) for p in cut]
 else:
  for a,b in zip(s['t'],s['t'][1:]+s['t'][:1]):
   it=interval(a[:2],b[:2],rect)
   if it is not None:values +=[a[2]+u*(b[2]-a[2]) for u in it]
 if values:
  mx=max(values);maximum=mx if maximum is None else max(maximum,mx);source_rows.append({'source':s['id'],'maximum_z_exact':str(mx),'intersection_dimension':'area/boundary included; zero-area not discarded'})
assert maximum is not None;bottom=q(float(v[:,2].min()));gap=bottom-maximum
for x,y,z in v:
 y+=789;base=math.atan2(x,y);aa=[math.radians(-25),math.radians(25)]+[base+k*math.pi for k in range(-2,3) if math.radians(-25)<=base+k*math.pi<=math.radians(25)]
 ys +=[-789+x*math.sin(a)+y*math.cos(a) for a in aa]
actual_min=min(ys);nominal=-828.632923505
out={'method':'Every actual source triangle clipped with exact Fraction arithmetic to a rectangle proven to enclose whole rotating frame projection via5degree endpoint hull plus Rtheta²/8+.0001; includes boundary/zero-projection source edges. No domain/line merging or small-area rejection.','rectangle':[[-65,-829],[65,-749]],'whole_motion_envelope_bounds':[lo.tolist(),hi.tolist()],'interpolation_representation_bound_m':err,'source_rows':source_rows,'max_actual_source_z_exact':str(maximum),'actual_frame_bottom_z_exact':str(bottom),'full_continuous_roof_gap_exact':str(gap),'full_continuous_roof_gap':float(gap),'actual_frame_y_extrema':[min(ys),max(ys)],'nominal_A_minY':nominal,'representation_difference_m':actual_min-nominal,'scope':'Clearance where actual ship source exists. A-approved frame free span beyond source is not required to have supporting source everywhere. Fixed feet separately exact-covered.','passed':gap>0 and abs(actual_min-nominal)<=1e-4};(RUN/'data/frame_source_exact_schema2.json').write_text(encode_json(out,indent=2));print('sources',len(source_rows),'maxsource',float(maximum),'gap',float(gap),'minY',actual_min);assert out['passed'],'Actual frame complete source-domain proof/finite overhang failed'
