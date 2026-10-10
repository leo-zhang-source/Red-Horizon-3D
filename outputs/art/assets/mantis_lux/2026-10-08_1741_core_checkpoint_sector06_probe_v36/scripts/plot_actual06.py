"""Scientific diagram of extracted actual sector06 triangles and failure coordinates, no model/image editing."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent.parent;A=json.loads((R/'data/actual_sector06.json').read_text());D=json.loads((R/'data/diagnosis.json').read_text());P=json.loads((R/'data/pair_audit06.json').read_text());base=A['B14.core.base.06']['evaluated'];carrier=A['B16.core.contact.carrier.06']['evaluated'];tset=set(D['carrier_domain']['top_triangle_ids']);bset=set(D['carrier_domain']['intended_lower_triangle_ids']);bad=P['self']['B16.core.contact.carrier.06']['unexpected'];badids=set([i for h in bad for i in [h['a'],h['b']]])
im=Image.new('RGB',(1440,960),'#0c1520');dr=ImageDraw.Draw(im);left=Image.new('RGB',(650,680),'#0c1520');right=Image.new('RGB',(650,680),'#0c1520');ld=ImageDraw.Draw(left);rd=ImageDraw.Draw(right);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',21);sm=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16)
dr.text((28,18),'Actual sector06 source + carrier — frozen P17 checkpoint',font=font,fill='white');dr.text((28,50),'Numeric XY diagrams of actual Blender triangles, not a render or repair proposal. Red = actual failure faces/edges.',font=sm,fill='#d1dbe0');dr.text((28,90),'Whole sector footprint',font=font,fill='white');dr.text((743,90),'Zoom: carrier seam at X≈−26.63, Y≈82.14 m',font=font,fill='white')
def full(p):return (15+(p[0]+51)*12.5,645-(p[1]-75)*12.5)
def zoom(p):return (20+(p[0]+29)*92,645-(p[1]-80)*105)
for t in base['triangles']:
 if t['role']=='upper':ld.polygon([full(p) for p in t['xyz']],fill='#203b58',outline='#49708d')
for t in carrier['triangles']:
 if t['id'] in bset:ld.line([full(p) for p in t['xyz']+[t['xyz'][0]]],fill='#d9a15f',width=1)
for t in carrier['triangles']:
 if t['id'] in tset:ld.line([full(p) for p in t['xyz']+[t['xyz'][0]]],fill='#62b58b',width=1)
for t in carrier['triangles']:
 if t['id'] in badids:
  rd.polygon([zoom(p) for p in t['xyz']],fill='#9b3944',outline='#ff6c73')
for t in carrier['triangles']:
 if t['id'] in bset:rd.line([zoom(p) for p in t['xyz']+[t['xyz'][0]]],fill='#d9a15f',width=1)
for t in carrier['triangles']:
 if t['id'] in tset:rd.line([zoom(p) for p in t['xyz']+[t['xyz'][0]]],fill='#62b58b',width=1)
for e in D['primary']['B16.core.contact.carrier.06']['nonmanifold_edges']:
 rd.line([zoom(p) for p in e['xyz']],fill='#ffdb61',width=4)
for h in bad:
 if 'point' in h:
  x,y=zoom(h['point']);rd.ellipse((x-3,y-3,x+3,y+3),fill='#ff4c59')
im.paste(left,(30,130));im.paste(right,(750,130));dr.text((28,850),'Blue: actual base06 upper triangles. Orange: intended carrier lower. Green: carrier top.',font=sm,fill='#d1dbe0');dr.text((28,875),'Actual carrier: 6 nonmanifold edges (yellow), 10 self contacts/overlaps (red). The source base06 itself is closed.',font=sm,fill='#d1dbe0');dr.text((28,900),'World XY positions preserved. Zoom shows all edges; projected overlaps are intentional diagnostic, not 3D occlusion.',font=sm,fill='#d1dbe0');im.save(R/'renders/preview/actual_sector06_failure_map_v2.png');print('actual_sector06_failure_map_v2.png generated from saved extractor data only')
