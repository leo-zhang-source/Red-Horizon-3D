"""Two-dimensional diagrams from saved numeric evidence only; no geometry solver or model."""
from pathlib import Path
from fractions import Fraction
import json,math
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent.parent
FONT='/System/Library/Fonts/Supplemental/Arial.ttf'
def num(v):return float(Fraction(v)) if isinstance(v,str) else float(v)
def draw_saved():
 s=json.loads((R/'data/state.json').read_text());part=s.get('part');p=R/'data'/('constraints_'+str(part)+'.json')
 if not p.exists():return []
 c=json.loads(p.read_text());rr=[[[(num(v[0]),num(v[1])) for v in ring] for ring in x['rings']] for x in c];allp=[v for r in rr[0] for v in r];failure=s.get('first_failure') or {};detail=failure.get('detail') or {};focus=detail.get('rings');focus=[[(num(v[0]),num(v[1])) for v in r] for r in focus] if focus else None
 targets=[('overview',allp)]
 if focus:targets.append(('failure_cell',[v for r in focus for v in r]))
 out=[]
 for name,pts in targets:
  x0=min(v[0] for v in pts);x1=max(v[0] for v in pts);y0=min(v[1] for v in pts);y1=max(v[1] for v in pts);dx=max(x1-x0,1e-12);dy=max(y1-y0,1e-12);margin=max(dx,dy)*.08;x0-=margin;x1+=margin;y0-=margin;y1+=margin;scale=min(1200/(x1-x0),740/(y1-y0))
  im=Image.new('RGB',(1440,1000),'#f5f5f2');d=ImageDraw.Draw(im);font=ImageFont.truetype(FONT,20);small=ImageFont.truetype(FONT,15)
  xy=lambda p:(110+(p[0]-x0)*scale,875-(p[1]-y0)*scale)
  for item,rings in zip(c,rr):
   color='#e66100' if 'foot' in item['id'] else '#57789a'
   for ring in rings:
    if len(ring)>=2:d.line([xy(v) for v in ring+[ring[0]]],fill=color,width=1)
  for ring in rr[0]:d.line([xy(v) for v in ring+[ring[0]]],fill='#151c25',width=3)
  if focus:
   for ring in focus:d.line([xy(v) for v in ring+[ring[0]]],fill='#d3203b',width=4)
  d.text((60,25),'P18 numeric domain evidence / '+str(part)+' / '+name,fill='#121a20',font=font)
  d.text((60,60),'Status: '+s['status']+'; failure: '+str(failure.get('code')),fill='#922020',font=small)
  d.text((60,92),'Frozen constraints: blue. Outline: black. Feet: orange. Failure cell: red.',fill='#121a20',font=small)
  d.text((60,930),'World XY in meters, equal scale. x=[%.12g, %.12g]  y=[%.12g, %.12g]'%(x0,x1,y0,y1),fill='#121a20',font=small)
  d.text((60,956),'No model created. Very narrow domains may be subpixel; exact coordinates remain in JSON.',fill='#121a20',font=small)
  target=R/'previews'/(name+'.png');target.parent.mkdir(exist_ok=True);im.save(target);out.append(str(target.relative_to(R)))
 (R/'data/diagram_paths.json').write_text(json.dumps(out,indent=2));return out
if __name__=='__main__':print(draw_saved())
