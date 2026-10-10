from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());D=json.loads((R/'data/source_partitions.json').read_text());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';raw=json.loads((B/'data/source_probe.json').read_text());font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19);small=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
for name,d in D.items():
 im=Image.new('RGB',(1200,850),'white');draw=ImageDraw.Draw(im);label=name.split('.')[-2];poly=Polygon(d['original_polygon']);x0,y0,x1,y1=poly.bounds;s=min(1000/(x1-x0),620/(y1-y0));pt=lambda p:(100+(p[0]-x0)*s,730-(p[1]-y0)*s);colors=['#a9cee9','#efc08a','#aad9b1','#dabbdc'];draw.text((45,25),label+' | Measured source layer groups | NOT A MODEL',fill='black',font=font)
 for i,g in enumerate(d['regions']):
  if g['area']<1:continue
  for pp in g['polygons']:
   draw.polygon([pt(p) for p in pp['boundary']],fill=colors[i%4],outline='grey')
   for h in pp['holes']:draw.polygon([pt(p) for p in h],fill='white')
  pp=max(g['polygons'],key=lambda q:Polygon(q['boundary'],q['holes']).area);rp=Polygon(pp['boundary'],pp['holes']).representative_point();draw.text(pt((rp.x,rp.y)),str(i+1),fill='black',font=font);draw.text((45,780+i*20),f"{g['id']}: {g['area']:.2f} m2 / {g['fraction']*100:.2f}%",fill='black',font=small)
 draw.line([pt(p) for p in d['original_polygon']+[d['original_polygon'][0]]],fill='black',width=3)
 for t in raw[name]['source_pool']:
  if t['source_object']=='hull.upper' and t['triangle_index'] in [159,688]:
   xy=t['vertices'];draw.line([pt(p) for p in xy+[xy[0]]],fill='red',width=3);p=[sum(v[k] for v in xy)/3 for k in [0,1]];draw.text(pt(p),str(t['triangle_index']),fill='red',font=font)
 im.save(R/'previews'/('source_layers_'+label+'.png'))
print('source layer data plots saved with Pillow')
