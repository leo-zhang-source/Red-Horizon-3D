import sys,json,math
sys.dont_write_bytecode=True
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
tris=[t for t in M.tri if max(p[1] for p in t['poly'])>=-860 and min(p[1] for p in t['poly'])<=-700]
def intervals(x):
 segs=[]
 for t in tris:
  if x<min(p[0] for p in t['poly'])-1e-8 or x>max(p[0] for p in t['poly'])+1e-8:continue
  ys=[]
  for a,b in zip(t['poly'],t['poly'][1:]+t['poly'][:1]):
   if abs(a[0]-x)<1e-8:ys.append(a[1])
   if (a[0]-x)*(b[0]-x)<0:ys.append(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]))
  if len(ys)>=2:segs.append([min(ys),max(ys)])
 merged=[]
 for a,b in sorted(segs):
  if merged and a<=merged[-1][1]+1e-7:merged[-1][1]=max(merged[-1][1],b)
  else:merged.append([a,b])
 return merged
outside=[];critical=[]
for i in range(64):
 x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64)
 angles=[math.radians(-25+j*.5) for j in range(101)];base=math.atan2(x,y)
 angles +=[base+k*math.pi for k in range(-2,3) if math.radians(-25)<=base+k*math.pi<=math.radians(25)]
 for a in angles:
  xx=x*math.cos(a)-y*math.sin(a);yy=-789+x*math.sin(a)+y*math.cos(a);spans=intervals(xx)
  if any(lo-1e-7<=yy<=hi+1e-7 for lo,hi in spans):continue
  ahead=[lo for lo,hi in spans if lo>yy]
  if ahead:outside.append({'vertex':i,'yaw_deg':math.degrees(a),'x':xx,'y':yy,'actual_same_x_source_start_y':min(ahead),'necessary_forward_shift_at_this_pose':min(ahead)-yy})
  else:outside.append({'vertex':i,'yaw_deg':math.degrees(a),'x':xx,'y':yy,'actual_same_x_source_start_y':None,'necessary_forward_shift_at_this_pose':None})
known=[r for r in outside if r['necessary_forward_shift_at_this_pose'] is not None];worst=max(known,key=lambda r:r['necessary_forward_shift_at_this_pose'])
result={'method':'actual source-triangle XY intervals at each frame vertex;0.5deg yaw plus exact vertexYcritical angles; no extrapolated deck','outside_vertex_pose_cases':len(outside),'worst_sampled_necessary_translation':worst,'central_actual_source_start_y':intervals(0)[0][0],'examples':sorted(known,key=lambda r:r['necessary_forward_shift_at_this_pose'],reverse=True)[:20],'interpretation':'a quantified real upper-frame projection overhang. Fixed foot andfoundation circle still fully source-covered. If upper-frame no-overhang is mandatory, at least the given positive-Y shift is necessary under this unchanged ellipse; not sufficient proof and not applied. Full source/other boundary/height/motion checks would be required under any changed parameters.','not_claimed':'global minimum design change or global impossibility; continuous nonpenetration remains separately certified'}
(RUN/'data/stern_boundary.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='examples'},indent=2))
