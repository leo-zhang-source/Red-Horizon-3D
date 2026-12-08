"""Saved-data-only source envelope witness. No Blender/model files read or written."""
from pathlib import Path
import json,time,math
RUN=Path(__file__).resolve().parent.parent;T=time.monotonic()
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
def clip(poly,tri):
 if area(tri)<0:tri=tri[::-1]
 for a,b in zip(tri,tri[1:]+tri[:1]):
  old=poly;poly=[]
  if not old:break
  p=old[-1];fp=cross(a,b,p)
  for q in old:
   fq=cross(a,b,q)
   if (fp>=0)!=(fq>=0):
    t=fp/(fp-fq);poly.append(tuple(p[i]+t*(q[i]-p[i]) for i in range(len(p))))
   if fq>=0:poly.append(q)
   p,fp=q,fq
 return poly
s=json.loads((RUN/'data/source_shell_geometry.json').read_text());raw=json.loads((RUN/'data/reference_target.json').read_text())['raw_vertices'];params=json.loads((RUN/'data/parameters.json').read_text());rows={}
for v in raw:rows.setdefault(round(v[1],5),[]).append(v)
rows=[sorted(v,key=lambda q:q[0]) for _,v in sorted(rows.items(),reverse=True)];profile=[]
for j,row in enumerate(rows):
 r=[];us=[-1,-.4,0,.4,1]
 for u in params['profile_u']:
  k=next((i for i in range(4) if us[i]<=u<=us[i+1]),3);t=(u-us[k])/(us[k+1]-us[k]);x=row[k][0]*(1-t)+row[k+1][0]*t;z=row[k][2]*(1-t)+row[k+1][2]*t;a=min(1,max(0,(1-abs(u))/.6));w=a*a*(3-2*a) if j not in (0,16) else 0;r.append((x,row[0][1],z,w))
 profile.append(r)
alltri=[]
for name,g in s.items():
 for ti,tr in enumerate(g['triangles']):
  v=[g['vertices'][i] for i in tr];den=cross(*v)
  if abs(den)<1e-12:continue
  box=(min(q[0] for q in v),max(q[0] for q in v),min(q[1] for q in v),max(q[1] for q in v))
  if box[1]<633 or box[0]>874 or box[3]<-410 or box[2]>-156:continue
  alltri.append((name,ti,v,den,box))
def z(t,q):
 v=t[2];return (cross(v[1],v[2],q)*v[0][2]+cross(v[2],v[0],q)*v[1][2]+cross(v[0],v[1],q)*v[2][2])/t[3]
def hits(q):
 out=[]
 for t in alltri:
  v=t[2];weights=[cross(v[1],v[2],q)/t[3],cross(v[2],v[0],q)/t[3],cross(v[0],v[1],q)/t[3]]
  if min(weights)>=-1e-9:out.append({'object':t[0],'triangle':t[1],'z':z(t,q),'normal_xy_area_signed':t[3]})
 return sorted(out,key=lambda x:x['z'],reverse=True)
source=[t for t in alltri if 'upper' in t[0]];witness=None;processed=0
for j in range(16):
 if witness:break
 for k in range(len(params['profile_u'])-1):
  if witness:break
  a,b,c,d=profile[j][k],profile[j][k+1],profile[j+1][k+1],profile[j+1][k]
  for tri in [(a,b,c),(a,c,d)]:
   if witness:break
   for t in source:
    poly=clip(list(tri),t[2])
    if len(poly)<3 or abs(area(poly))<1e-12:continue
    qs=poly+[tuple(sum(q[i] for q in poly)/len(poly) for i in range(4))];probes=[]
    for q in qs:
     h=hits(q);assert h,'No source';probes.append({'xy':list(q[:2]),'source_z':z(t,q),'delta':z(t,q)-h[0]['z'],'hits':h[:6]})
    ds=[v['delta'] for v in probes];processed+=1
    if not all(v<-.002 for v in ds) and max(abs(v) for v in ds)>=.002:
     witness={'profile_cell':[j,k],'source':{'object':t[0],'triangle':t[1],'world_vertices':t[2],'signed_xy_area':t[3]},'polygon':poly,'area':abs(area(poly)),'probes':probes};break
    assert time.monotonic()-T<100,'Diagnostic time cap'
result={'scope':'saved actual Blender arrays only; no model rebuild','source_counts':{k:len(v['triangles']) for k,v in s.items()},'local_source_candidates':len(alltri),'processed_polygons':processed,'witness':witness,'seconds':time.monotonic()-T}
p=RUN/'data/source_witness_v1.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n');print(json.dumps(result,ensure_ascii=False))
