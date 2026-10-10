"""Scientific diagrams from immutable extracted actual data; no model or source-image editing."""
import json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent.parent;a=json.loads((R/'data/actual_geometry.json').read_text())['B16.core.contact.outer.1']['evaluated'];m=json.loads((R/'data/interface_metrics.json').read_text());c=json.loads((R/'data/interface_map.json').read_text());s=json.loads((R/'data/summary.json').read_text())
f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',24);sm=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
im=Image.new('RGB',(1440,900),'#101820');d=ImageDraw.Draw(im);d.text((30,18),'ACTUAL outer.1 — full topology and protected upper interface',font=f,fill='white');d.text((30,57),'Frozen B25 t0 only. Numeric projection, no proposed shape or model rendering.',font=sm,fill='#bcc6cf')
# XY upper contact map and XZ actual lower/upper/sidewall projection.
for j,title in enumerate(['Top XY / full brace contact polygons','Oblique wireframe / all actual edges']):d.text((30+720*j,110),title,font=f,fill='white')
xy=lambda p:(55+(p[0]-1)*52,780-(p[1]-114)*52)
for t in a['triangles']:
 if t['role']=='upper':d.polygon([xy(p) for p in t['xyz']],fill='#354857',outline='#83929d')
for cell in m['brace_contact_cells']:d.polygon([xy(p) for p in cell['shoe_xyz']],fill='#498776',outline='#8abfaa')
# orthographic oblique coordinates with common linear scale, bounds fit within right panel
v=a['vertices'];project=lambda p:(p[0]-.55*(p[1]-114),p[2]+.35*(p[1]-114));q=[project(p) for p in v];xmin,xmax=min(p[0] for p in q),max(p[0] for p in q);ymin,ymax=min(p[1] for p in q),max(p[1] for p in q);scale=min(610/(xmax-xmin),580/(ymax-ymin));pr=lambda p:(775+(project(p)[0]-xmin)*scale,785-(project(p)[1]-ymin)*scale)
cols={'upper':'#498776','lower':'#c18a4b','vertical':'#3f5266'}
for t in sorted(a['triangles'],key=lambda t:sum(p[1] for p in t['xyz']),reverse=True):d.line([pr(p) for p in t['xyz']+[t['xyz'][0]]],fill=cols[t['role']],width=1)
for e in c['upper_perimeter']:d.line([pr(p) for p in e['xyz']],fill='#9dffcc',width=3)
for e in c['lower_perimeter']:d.line([pr(p) for p in e['xyz']],fill='#ffcc66',width=3)
d.text((30,820),'Left green: contact within .02m. Right: all edges, no hidden-line removal.',font=sm,fill='white');d.text((30,852),f"Vertical thickness {s['thickness_range'][0]:.6f}–{s['thickness_range'][1]:.6f} m; full 3D Euclidean minimum thickness not claimed.",font=sm,fill='#bcc6cf');im.save(R/'renders/preview/actual_shoe_scope_v2.png');print('Saved actual_shoe_scope_v2.png from actual extracted geometry')
