"""Ephemeral analytical surfaces for numeric checks/2D diagrams. No DCC creation or export."""
from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
P=json.loads((RUN/'data/proposed_parameters.json').read_text());S=json.loads((RUN/'data/seat_exact_domains.json').read_text())
def evalp(p,v):return p[0]*v[0]+p[1]*v[1]+p[2]
def fan(p):return [[p[0],p[i],p[i+1]] for i in range(1,len(p)-1)]
def ear(p):
 # Ear clip a simple counterclockwise 2D profile; used for numerical surface domains only.
 cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))<0:p=list(reversed(p))
 ids=list(range(len(p)));out=[]
 while len(ids)>3:
  for i,b in enumerate(ids):
   a,c=ids[i-1],ids[(i+1)%len(ids)]
   if cross(p[a],p[b],p[c])<=1e-8:continue
   if any(all(cross(u,v,p[j])>=-1e-8 for u,v in [(p[a],p[b]),(p[b],p[c]),(p[c],p[a])]) for j in ids if j not in [a,b,c]):continue
   out.append([p[a],p[b],p[c]]);ids.pop(i);break
  else:raise ValueError('profile cannot triangulate')
 out.append([p[i] for i in ids]);return out

def mesh_tri(d):return [[d['vertices'][i] for i in t] for t in d['triangles']]
def annulus(profile):
 rings=[[[r*math.cos(i*math.tau/64),P['roots']['yaw'][1]+r*math.sin(i*math.tau/64),z] for i in range(64)] for r,z in profile]
 return [tri for a,b in zip(rings,rings[1:]+rings[:1]) for i in range(64) for tri in fan([a[i],a[(i+1)%64],b[(i+1)%64],b[i]])]
def proposed(full):
 result={};cells=S['cells'];seat=[]
 for c in cells:
  for plane in ['bottom_plane','top_plane']:seat +=fan([[*v,evalp(c[plane],v)] for v in c['polygon']])
 # External sidewall segments recover complete source/upper breaks from cell perimeter.
 footprint=P['fixed_seat']['footprint']
 for a,b in zip(footprint,footprint[1:]+footprint[:1]):
  dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy;events=[0.,1.]
  for c in cells:
   for v in c['polygon']:
    t=((v[0]-a[0])*dx+(v[1]-a[1])*dy)/l2
    if -1e-7<t<1+1e-7 and abs(dx*(v[1]-a[1])-dy*(v[0]-a[0]))<1e-5:events.append(max(0,min(1,t)))
  events=sorted(set(round(t,10) for t in events))
  for t,u in zip(events,events[1:]):
   if u-t<1e-8:continue
   p=[a[0]+t*dx,a[1]+t*dy];q=[a[0]+u*dx,a[1]+u*dy];mid=[(p[k]+q[k])/2 for k in [0,1]]
   matches=[c for c in cells if all((v[0]-w[0])*(mid[1]-w[1])-(v[1]-w[1])*(mid[0]-w[0])>=-1e-5 for w,v in zip(c['polygon'],c['polygon'][1:]+c['polygon'][:1]))]
   assert matches
   c=max(matches,key=lambda c:evalp(c['bottom_plane'],mid))
   seat+=fan([[*p,evalp(c['bottom_plane'],p)],[*q,evalp(c['bottom_plane'],q)],[*q,evalp(c['top_plane'],q)],[*p,evalp(c['top_plane'],p)]])
 result['B14.laser.fitted_plinth']=seat
 for name in ['foundation','inlay']:
  d=P[name];ri,ro=d['radii'];a,b=d['z'];result[d['id']]=annulus([[ri,a],[ro,a],[ro,b],[ri,b]])
 result[P['bearing']['id']]=annulus(P['bearing']['cross_section_radius_z'])
 p=[[P['yaw_frame']['ellipse'][0]*math.cos(i*math.tau/64),P['roots']['yaw'][1]+P['yaw_frame']['ellipse'][1]*math.sin(i*math.tau/64)] for i in range(64)];a,b=P['yaw_frame']['z'];result[P['yaw_frame']['id']]=fan([[*v,a] for v in p])+fan([[*v,b] for v in p])+[t for u,v in zip(p,p[1:]+p[:1]) for t in fan([[*u,a],[*v,a],[*v,b],[*u,b]])]
 profile=P['yokes']['yz_profile']
 for name,(a,b) in zip(P['yokes']['ids'],P['yokes']['x_intervals']):
  result[name]=[[[x,*v] for v in t] for x in [a,b] for t in ear(profile)]+[t for u,v in zip(profile,profile[1:]+profile[:1]) for t in fan([[a,*u],[b,*u],[b,*v],[a,*v]])]
 for n in P['body_ids']:result[n]=[[[x,y-8,z] for x,y,z in t] for t in mesh_tri(full['current'][n])]
 for n in full['current']:
  if n.startswith(('B14.laser.trunnion.','B14.laser.yoke_trim.','B14.laser.axle_cap.')):result[n]=[[[x,y-16,z-14] for x,y,z in t] for t in mesh_tri(full['current'][n])]
 return result

def transform(tris,yaw,pitch=0,optical=False):
 a=math.radians(-pitch);b=math.radians(yaw);out=[]
 for t in tris:
  q=[]
  for x,y,z in t:
   if optical:u,v=y-P['roots']['pitch'][1],z-P['roots']['pitch'][2];y=P['roots']['pitch'][1]+u*math.cos(a)-v*math.sin(a);z=P['roots']['pitch'][2]+u*math.sin(a)+v*math.cos(a)
   u,v=x,y-P['roots']['yaw'][1];x=u*math.cos(b)-v*math.sin(b);y=P['roots']['yaw'][1]+u*math.sin(b)+v*math.cos(b);q.append([x,y,z])
  out.append(q)
 return out
