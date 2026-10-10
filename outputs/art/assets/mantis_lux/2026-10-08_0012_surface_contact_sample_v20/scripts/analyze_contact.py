from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
s=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17/data/source_shell_geometry.json').read_text());contact=json.loads((RUN/'data/contact_a2.json').read_text());tri=[]
for name,g in s.items():
 if 'upper' not in name:continue
 for fi,f in enumerate(g['triangles']):
  a,b,c=[g['vertices'][i] for i in f];den=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
  if abs(den)<1e-8:continue
  tri.append((name,fi,a,b,c,den,[min(p[j] for p in [a,b,c]) for j in range(2)],[max(p[j] for p in [a,b,c]) for j in range(2)]))
def z_plane(t,x,y):
 _,_,a,b,c,den,lo,hi=t;u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/den;v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/den;return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]),u,v

def top(x,y):
 hits=[]
 for t in tri:
  lo,hi=t[-2:]
  if not(lo[0]-1e-5<=x<=hi[0]+1e-5 and lo[1]-1e-5<=y<=hi[1]+1e-5):continue
  z,u,v=z_plane(t,x,y)
  if u>=-1e-6 and v>=-1e-6 and u+v<=1+1e-6:hits.append((z,t))
 return max(hits,key=lambda x:x[0]) if hits else (None,None)
res={}
for n,d in contact.items():
 rows=d['samples'];groups={}
 for row in rows:groups.setdefault(row['triangle'],[]).append(row)
 oldbad=[];futurebad=[];raydiff=[];planes={}
 for fi,rr in groups.items():
  a,b,c=rr[0]['point'],rr[8]['point'],rr[44]['point'];cent=[sum(p[j] for p in [a,b,c])/3 for j in range(3)];zz,plane=top(*cent[:2]);assert plane
  planes[fi]={'source':plane[:2],'centroid':cent,'plane_corners':[z_plane(plane,*p[:2])[0] for p in [a,b,c]],'candidate_corners':[p[2] for p in [a,b,c]]}
  for ri,row in enumerate(rr):
   p=row['point'];tz,tt=top(*p[:2]);assert tz is not None
   gap=p[2]-tz;proposed=z_plane(plane,*p[:2])[0]+.005-tz
   if abs(gap)>.02:oldbad.append({'triangle':fi,'point':p,'correct_gap':gap,'ray_gap':row['gap']})
   if abs(proposed)>.02:futurebad.append({'triangle':fi,'sample_index':ri,'point':p,'gap':proposed,'selected_source':plane[:2],'local_top':tt[:2]})
   if abs(tz-row['source_point'][2])>.02:raydiff.append({'triangle':fi,'sample_index':ri,'point':p,'algebraic_top':tz,'ray_z':row['source_point'][2]})
 res[n]={'old_gap_over002':len(oldbad),'proposed_plane_gap_over002':len(futurebad),'ray_discrepancy_over002':len(raydiff),'worst_original':sorted(oldbad,key=lambda r:abs(r['correct_gap']),reverse=True)[:10],'proposed_failures':futurebad,'ray_discrepancies':raydiff,'cell_planes':planes}
(RUN/'data/contact_method_analysis.json').write_text(json.dumps(res,indent=2));print(json.dumps({n:{k:v for k,v in r.items() if k not in ['proposed_failures','ray_discrepancies','cell_planes','worst_original']} for n,r in res.items()},indent=2))
