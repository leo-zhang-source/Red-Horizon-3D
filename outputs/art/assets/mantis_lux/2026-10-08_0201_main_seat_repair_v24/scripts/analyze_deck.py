"""Exact source-triangle plane/convex-footprint arrangement, numeric only."""
from pathlib import Path
import json,math,time,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent;T=time.monotonic()
D=json.loads((RUN/'data/actual_geometry.json').read_text());EPS=1e-8
area=lambda p:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
signed=lambda p:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def cut(p,line,sign=1):
 out=[];fn=lambda q:sign*(line[0]*q[0]+line[1]*q[1]+line[2])
 for a,b in zip(p,p[1:]+p[:1]):
  u,v=fn(a),fn(b)
  if u>=-EPS:out.append(a)
  if (u<0)!=(v<0):out.append([a[i]+(b[i]-a[i])*u/(u-v) for i in [0,1]])
 # remove near duplicates
 clean=[]
 for q in out:
  if not clean or math.dist(q,clean[-1])>1e-7:clean.append(q)
 if len(clean)>1 and math.dist(clean[0],clean[-1])<1e-7:clean.pop()
 return clean if len(clean)>=3 and area(clean)>1e-7 else []
def lines(poly):return [(a[1]-b[1],b[0]-a[0],a[0]*b[1]-b[0]*a[1]) for a,b in zip(poly,poly[1:]+poly[:1])]
def clip(p,domain):
 for line in lines(domain):
  p=cut(p,line)
  if not p:break
 return p
def plane(v):
 a,b,c=v;dx1,dy1=b[0]-a[0],b[1]-a[1];dx2,dy2=c[0]-a[0],c[1]-a[1];det=dx1*dy2-dx2*dy1
 if abs(det)<1e-8:return None
 ux=((b[2]-a[2])*dy2-(c[2]-a[2])*dy1)/det;uy=(dx1*(c[2]-a[2])-dx2*(b[2]-a[2]))/det
 return [ux,uy,a[2]-ux*a[0]-uy*a[1]]
tri=[]
for name,d in D['source_deck'].items():
 for idx,f in enumerate(d['triangles']):
  v=[d['vertices'][i] for i in f];pl=plane(v)
  if pl is None:continue
  poly=[p[:2] for p in v]
  if signed(poly)<0:poly.reverse()
  tri.append({'id':[name,idx],'poly':poly,'plane':pl})
evalz=lambda t,p:t['plane'][0]*p[0]+t['plane'][1]*p[1]+t['plane'][2]
inside=lambda t,p:all(cross(a,b,p)>=-1e-6 for a,b in zip(t['poly'],t['poly'][1:]+t['poly'][:1]))
def height(x,y):
 ts=[t for t in tri if inside(t,(x,y))];assert ts,(x,y)
 t=max(ts,key=lambda t:evalz(t,(x,y)));return evalz(t,(x,y)),t['id']
y0=-786.;z0=height(0,y0)[0];slope=(height(0,y0+10)[0]-height(0,y0-10)[0])/20;angle=math.atan(slope)
def analyze(name,domain):
 sources=[]
 for t in tri:
  poly=clip(t['poly'],domain)
  if poly:sources.append(dict(t,clipped=poly))
 unique={}
 def addline(line):
  a,b,c=line;norm=math.hypot(a,b)
  if norm<1e-9:return
  a,b,c=a/norm,b/norm,c/norm
  if a<0 or (abs(a)<1e-10 and b<0):a,b,c=-a,-b,-c
  unique[tuple(round(v,7) for v in (a,b,c))]=(a,b,c)
 for t in sources:
  for line in lines(t['clipped']):addline(line)
 for i,a in enumerate(sources):
  for b in sources[i+1:]:
   overlap=clip(a['clipped'],b['poly'])
   if overlap and area(overlap)>1e-7:
    dif=[u-v for u,v in zip(a['plane'],b['plane'])];values=[dif[0]*p[0]+dif[1]*p[1]+dif[2] for p in overlap]
    if min(values)<-1e-7 and max(values)>1e-7:addline(dif)
 cells=[domain]
 for line in unique.values():
  new=[]
  for c in cells:
   values=[line[0]*p[0]+line[1]*p[1]+line[2] for p in c]
   if min(values)<-1e-7 and max(values)>1e-7:new.extend(p for sign in [1,-1] if (p:=cut(c,line,sign)))
   else:new.append(c)
  cells=new
 result=[];miss=0.;zs=[];intercepts=[]
 for c in cells:
  center=[sum(v[k] for v in c)/len(c) for k in [0,1]];ts=[t for t in sources if inside(t,center)]
  if not ts:miss+=area(c);continue
  top=max(ts,key=lambda t:evalz(t,center));vals=[evalz(top,p) for p in c];zs+=vals;intercepts +=[z-slope*(p[1]-y0) for p,z in zip(c,vals)];result.append({'polygon':c,'area_m2':area(c),'source_triangle':top['id'],'source_plane':top['plane'],'z_range':[min(vals),max(vals)]})
 out={'name':name,'domain':domain,'area_m2':area(domain),'covered_area_m2':sum(c['area_m2'] for c in result),'missing_area_m2':miss,'source_z_range':[min(zs),max(zs)],'tangent_reference_intercept_range':[min(intercepts),max(intercepts)],'plane_with_vertical_3m_clearance_intercept':max(intercepts)+3,'resulting_vertical_seat_depth_range':[3,max(intercepts)-min(intercepts)+3],'cell_count':len(result),'cells':result,'source_count':len(sources)}
 assert abs(out['covered_area_m2']+miss-out['area_m2'])<.002
 return out
queries=[('current_static_ring',D['projected_convex_domains']['static_ring_convex_envelope']),('current_yaw_13_pose_convex',D['projected_convex_domains']['yaw_13_pose_convex_envelope'])]
for r in [48,56,64]:queries.append(('slope_aligned_radius_'+str(r),[[r*math.cos(i*math.tau/64),y0+r*math.sin(i*math.tau/64)*math.cos(angle)] for i in range(64)]))
results=[analyze(n,p) for n,p in queries]
out={'source_geometry_sha256':hashlib.sha256((RUN/'data/actual_geometry.json').read_bytes()).hexdigest(),'center_xy':[0,y0],'center_source_z':z0,'centerline_slope':slope,'slope_angle_deg':math.degrees(angle),'centerline_source_triangles':[height(0,y0+v) for v in [-10,0,10]],'queries':results,'seconds':time.monotonic()-T,'status':'numeric alternatives only; no model or approved axis change','limits':['64-sided conservative input polygons are exactly analyzed; not exact analytic circles','proposed slope-aligned yaw entails directional elevation coupling; P/A disposition required','no alternative moving-clearance validation yet']}
(RUN/'data/deck_domains.json').write_text(json.dumps(out,indent=2));print(json.dumps(dict(out,queries=[{k:v for k,v in r.items() if k not in ['cells','domain']} for r in results]),indent=2))
