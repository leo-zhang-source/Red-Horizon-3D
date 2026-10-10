from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda n:json.loads((R/'data'/n).read_text());D=load('bridge_proposal_v3.json');M=load('metrics_sections_v3.json');U=load('updated_proposal_final_v3.json');O=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26/data/candidate_proposal_v2.json').read_text());F=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22);S=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16);colors=['#8dbbdb','#e5bc7d','#9acda4']
im=Image.new('RGB',(1540,760),'white');d=ImageDraw.Draw(im);d.text((35,20),'B27 v3 / same-body local bridge / NUMERIC PLAN, NOT A MODEL',fill='black',font=F)
for side,(title,p) in enumerate([('B26: rejected internal slot',O),('B27: slot filled, exterior / seams / feet preserved',U)]):
 plate=p['plates']['B14.shield.inner.1'];poly=Polygon(plate['original_polygon']);x0,y0,x1,y1=poly.bounds;scale=min(650/(x1-x0),530/(y1-y0));pt=lambda q:(50+side*755+(q[0]-x0)*scale,640-(q[1]-y0)*scale);d.text((35+side*755,65),title,fill='black',font=S)
 for i,part in enumerate(plate['parts']):
  g=part['geometry'];d.polygon([pt(v) for v in g['boundary']],fill=colors[i],outline='#4b6172')
  for h in g['holes']:d.polygon([pt(v) for v in h],fill='#dddddd')
  for f in part['feet']:d.line([pt(v) for v in f['polygon_xy']+[f['polygon_xy'][0]]],fill='#a02f31',width=2)
 if side:
  d.line([pt(v) for v in D['local_boundary']],fill='#8a3caf',width=2);d.text((790,688),'Purple: declared analysis/join region only; no raised strip or seam',fill='#69388a',font=S)
 else:d.text((35,688),'Grey slot: 305.811476 m2; original source below stays unchanged',fill='#555555',font=S)
d.text((35,723),'Local region 205.8746 x 3.5000 m; both long sides connect continuously to existing main armor',fill='black',font=S);im.save(R/'previews/final/plan_before_after.png')
# Each profile uses true numeric Z; transverse length differs from micro-view.
keys=['start','worst_gap','minimum_clearance','mid','end','worst_microgap'];im=Image.new('RGB',(1580,1320),'white');d=ImageDraw.Draw(im);d.text((30,18),'B27 v3 / transverse source + proposed 3 m body sections / NOT A MODEL',fill='black',font=F)
for i,key in enumerate(keys):
 sec=M['sections'][key];rows=[q for q in sec['rows'] if q['highest'] is not None and q['bottom'] is not None];ox=40+(i%2)*790;oy=75+(i//2)*405;xx=[q['w'] for q in rows];yy=[q['highest'] for q in rows]+[q['top'] for q in rows];xmin,xmax=min(xx),max(xx);ymin,ymax=min(yy)-.5,max(yy)+.5;pt=lambda x,y:(ox+55+(x-xmin)/(xmax-xmin)*640,oy+300-(y-ymin)/(ymax-ymin)*240)
 d.text((ox,oy),key+f" / along-slot t={sec['station_t']:.6f} m",fill='black',font=S)
 for a,b in zip(rows,rows[1:]):
  d.polygon([pt(a['w'],a['bottom']),pt(a['w'],a['top']),pt(b['w'],b['top']),pt(b['w'],b['bottom'])],fill='#8dbbdb');d.line([pt(a['w'],a['highest']),pt(b['w'],b['highest'])],fill='black',width=2)
 for k in range(4):
  y=ymin+(ymax-ymin)*k/3;d.text((ox,pt(xmin,y)[1]-7),f'{y:.2f}',fill='black',font=S)
 if key=='worst_microgap':label=f'Transverse width {(xmax-xmin)*1e6:.1f} micrometres (magnified source crack)'
 else:label=f'Transverse coordinate {xmin:.3f} to {xmax:.3f} m'
 d.text((ox,oy+325),label,fill='black',font=S);d.text((ox,oy+352),'Black=existing highest source; blue=proposed body; Z in m',fill='#555555',font=S)
im.save(R/'previews/final/transverse_sections.png')
sec=M['sections']['longitudinal'];rows=[q for q in sec['rows'] if q['highest'] is not None and q['bottom'] is not None];im=Image.new('RGB',(1500,650),'white');d=ImageDraw.Draw(im);yy=[q['highest'] for q in rows]+[q['top'] for q in rows];lo,hi=min(yy)-3,max(yy)+3;pt=lambda t,z:(80+t/D['basis']['length']*1330,545-(z-lo)/(hi-lo)*420);d.text((30,25),'B27 v3 / full-length centreline section / illustrative samples, NOT A MODEL',fill='black',font=F)
for a,b in zip(rows,rows[1:]):
 d.polygon([pt(a['t'],a['bottom']),pt(a['t'],a['top']),pt(b['t'],b['top']),pt(b['t'],b['bottom'])],fill='#8dbbdb');d.line([pt(a['t'],a['highest']),pt(b['t'],b['highest'])],fill='black',width=2)
for k in range(6):
 t=D['basis']['length']*k/5;d.text((pt(t,lo)[0]-10,560),f'{t:.1f}',fill='black',font=S);zz=lo+(hi-lo)*k/5;d.text((5,pt(0,zz)[1]-8),f'{zz:.1f}',fill='black',font=S)
d.text((30,605),'Along-slot metres / World Z metres. Full-domain source evidence uses all clipped triangle domains, not this sampled line.',fill='black',font=S);im.save(R/'previews/final/full_length_section.png');print('3 numeric diagram sheets saved')
