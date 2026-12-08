from pathlib import Path
from fractions import Fraction as F
import json,hashlib,time
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
SOURCE=ROOT/'outputs/art/assets/mantis_lux/2026-10-11_0109_single_fin_root_v59/data/source_shell_geometry.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(SOURCE);src=json.loads(SOURCE.read_text());start=time.monotonic();prepared=[]
for obj,g in src.items():
 for ti,ids in enumerate(g['triangles']):
  raw=[g['vertices'][i] for i in ids];a,b,c=[tuple(F(x) for x in v) for v in raw]
  den=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
  if den:prepared.append((obj,ti,a,b,c,den,tuple((min(v[i] for v in raw),max(v[i] for v in raw)) for i in (0,1))))
groups=[]
for label,xs,ys in [('A','834.241229','-341.584499'),('B','711.327101','-271.825371')]:
 rows=[]
 for name,dx,dy in [('center','0','0'),('x_minus','-.001','0'),('x_plus','.001','0'),('y_minus','0','-.001'),('y_plus','0','.001')]:
  x,y=F(xs)+F(dx),F(ys)+F(dy);hits=[]
  for obj,ti,a,b,c,den,box in prepared:
   if not F(box[0][0])<=x<=F(box[0][1]) or not F(box[1][0])<=y<=F(box[1][1]):continue
   u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/den
   v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/den
   if u>=0 and v>=0 and u+v<=1:
    z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);hits.append({'object':obj,'triangle':ti,'z_m':float(z),'z_exact':str(z),'barycentric_min':float(min(u,v,1-u-v)),'winding_sign':1 if den>0 else -1})
  hits.sort(key=lambda h:F(h['z_exact']),reverse=True)
  rows.append({'sample':name,'xy_decimal':[str(float(x)),str(float(y))],'top':hits[0] if hits else None,'hits':hits})
 groups.append({'point':label,'samples':rows,'neighborhood_top_height_range_m':max(r['top']['z_m'] for r in rows if r['top'])-min(r['top']['z_m'] for r in rows if r['top'])})
after=sha(SOURCE);assert before==after
result={'input':str(SOURCE.relative_to(ROOT)),'sha256_before':before,'sha256_after':after,'coordinates':'given rounded decimal centers plus exact decimal +/-0.001; not unrounded B coordinates','groups':groups,'elapsed_seconds':time.monotonic()-start,'scope':'all four exported world shells, exact rational barycentric inclusion, no normal filtering, no B algorithm/Blender','limits':'finite neighborhood samples; no proof of entire source envelope continuity or B unrounded vertex position'}
with (RUN/'data/neighborhoods.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({'groups':[{**g,'samples':[{'sample':r['sample'],'xy':r['xy_decimal'],'top':r['top'],'next':r['hits'][1:3]} for r in g['samples']]} for g in groups],'elapsed_seconds':result['elapsed_seconds']},ensure_ascii=False))
