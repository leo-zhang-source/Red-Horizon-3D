"""Conservative occupied-below-roof exclusion for the original open hull upper mesh."""
import sys,json,math,time
sys.dont_write_bytecode=True
import numpy as np
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());G=proposed(F);sources=[]
for t in M.tri:
 poly=t['poly'];sources.append((t,np.array([min(p[0] for p in poly),min(p[1] for p in poly)]),np.array([max(p[0] for p in poly),max(p[1] for p in poly)])))
def line_clip(a,b,poly):
 lo,hi=0.,1.
 for p,q in zip(poly,poly[1:]+poly[:1]):
  da=(q[0]-p[0])*(a[1]-p[1])-(q[1]-p[1])*(a[0]-p[0]);db=(q[0]-p[0])*(b[1]-p[1])-(q[1]-p[1])*(b[0]-p[0]);delta=db-da
  if abs(delta)<1e-12:
   if da<-1e-8:return []
  elif delta>0:lo=max(lo,-da/delta)
  else:hi=min(hi,-da/delta)
 if lo>hi+1e-9:return []
 return [[a[k]+(b[k]-a[k])*u for k in range(3)] for u in [max(0,lo),min(1,hi)]]
static=[]
for n,ts in G.items():
 vals=[];pairs=0
 for t in ts:
  tt=np.array(t);lo=tt[:,:2].min(axis=0);hi=tt[:,:2].max(axis=0);plane=M.plane(t);poly=[p[:2] for p in t]
  if M.signed(poly)<0:poly.reverse()
  for source,sl,sh in sources:
   if np.any(hi<sl-1e-8) or np.any(sh<lo-1e-8):continue
   pts=[]
   if plane is not None:
    cut=M.clip(poly,source['poly'])
    if cut:pts=[[x,y,plane[0]*x+plane[1]*y+plane[2]] for x,y in cut]
   else:
    for a,b in zip(t,t[1:]+t[:1]):pts+=line_clip(a,b,source['poly'])
   if pts:pairs+=1;vals +=[p[2]-M.evalz(source,p) for p in pts]
  
 static.append({'part':n,'source_pairs':pairs,'minimum_gap_over_actual_domain':min(vals) if vals else None})
# All-interval vertical separating half-space test. Plane extrapolation is a conservative
# inequality ONLY: positive on a superset proves positive on actual source domain; no geometry is built from it.
fixed=['B14.laser.fitted_plinth','B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay'];rows=[];uncertain=[]
for n,ts in G.items():
 if n in fixed:continue
 opt=n in P['body_ids'];v=np.array(ts).reshape(-1,3);rp=np.linalg.norm(v-np.array(P['roots']['pitch']),axis=1).max() if opt else 0;ry=rp+37 if opt else np.linalg.norm(v[:,:2]-np.array([0,-789]),axis=1).max()
 for ya in range(-25,25,5):
  for pa in ([i*2.5 for i in range(8)] if opt else [0]):
   pb=pa+2.5 if opt else 0;err=ry*math.radians(5)**2/8+rp*math.radians(pb-pa)**2/8
   corners=np.stack([np.asarray(transform(ts,y,p,opt)) for y,p in [(ya,pa),(ya+5,pa),(ya,pb),(ya+5,pb)]],axis=1).reshape(len(ts),12,3);lo=corners[:,:,:2].min(axis=1)-err;hi=corners[:,:,:2].max(axis=1)+err;count=bad=0;mingap=1e9
   for s,sl,sh in sources:
    ids=np.where(np.all(lo<=sh,axis=1)&np.all(sl<=hi,axis=1))[0]
    if not len(ids):continue
    a,b,c=s['plane'];q=corners[ids];lower=(q[:,:,2]-a*q[:,:,0]-b*q[:,:,1]-c).min(axis=1)-err*math.sqrt(1+a*a+b*b);count+=len(ids);mingap=min(mingap,float(lower.min()));un=ids[lower<=1e-7];bad+=len(un)
    if len(un):uncertain.append({'part':n,'yaw':[ya,ya+5],'pitch':[pa,pb],'source':s['id'],'count':len(un),'triangles':[int(i) for i in un[:8]],'minimum_conservative_bound':float(lower.min())})
   rows.append({'part':n,'yaw':[ya,ya+5],'pitch':[pa,pb],'pairs':count,'uncertain':bad,'minimum_conservative_gap':mingap if count else None})
out={'neutral_full_actual_projection_clip':static,'continuous_vertical_certificates':rows,'unresolved':uncertain,'scope':'actual original hull.upper+repair_skin highest-envelope occupied-below-roof superset; outside this superset implies not contained in ship roof material even though original hull.upper topology is open','method':'static actual projected triangle/edge clipping; continuous corner hull+Rtheta^2/8 ball, test positive half-space on conservative supersets of each real source triangle domain; never source-plane extrapolation used as geometry','limits':['positive certificates sufficient, unresolved not automatically collision','source occupied-below-roof is conservative diagnostic definition, not a repaired/watertight original hull','no geometry change']}
(RUN/'data/source_exclusion.json').write_text(json.dumps(out,indent=2));print('static',[(r['part'],r['minimum_gap_over_actual_domain']) for r in static]);print('continuous interval rows',len(rows),'unresolved',len(uncertain));print(json.dumps(uncertain[:5],indent=2))
