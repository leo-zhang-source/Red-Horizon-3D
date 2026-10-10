from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon
R=Path(__file__).resolve().parent.parent;load=lambda p:json.loads(p.read_text());P=load(R/'data/candidate_proposal_v2.json');A=load(R/'data/assessment_sections_complete.json');font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22);small=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',17);colors=['#86b6dc','#e8b673','#91c895']
for name,plate in P['plates'].items():
 im=Image.new('RGB',(1400,1000),'#fcfcfa');d=ImageDraw.Draw(im);poly=Polygon(plate['original_polygon']);x0,y0,x1,y1=poly.bounds;s=min(1100/(x1-x0),650/(y1-y0));xy=lambda p:(100+(p[0]-x0)*s,790-(p[1]-y0)*s)
 d.text((45,22),'B26_P1 / '+name+' / NUMERIC PROPOSAL - NOT A MODEL',fill='black',font=font);d.text((45,60),'Black: original boundary   Grey: exposed original shell   Red: proposed actual-source feet',fill='black',font=small);d.polygon([xy(p) for p in plate['original_polygon']],fill='#dddddd',outline='black')
 for j,p in enumerate(plate['parts']):
  g=p['geometry'];d.polygon([xy(v) for v in g['boundary']],fill=colors[j],outline='#334b5f')
  for h in g['holes']:d.polygon([xy(v) for v in h],fill='#dddddd')
  rp=Polygon(g['boundary'],g['holes']).representative_point();d.text(xy([rp.x,rp.y]),p['id'],fill='black',font=font)
  for c in p['feet']:d.line([xy(v) for v in c['polygon_xy']+[c['polygon_xy'][0]]],fill='#aa2433',width=3);d.text(xy(c['center']),c['id'].split('.')[-1],fill='#aa2433',font=small)
  d.text((45,840+j*27),f"{p['id']}: {p['area']:.1f} m2 | {p['fraction_of_original']*100:.2f}% original | {len(p['feet'])} proposed feet",fill='black',font=small)
 
 if 'inner' in name:d.text((45,105),'OPEN ISSUE: 203.875 x 1.5 m internal slot is retained in this candidate; not approved.',fill='#ad2033',font=small)
 else:d.text((45,105),'Local retreat removes the LOW corner beside source159; original source is unchanged.',fill='#444444',font=small)
 d.line([xy(v) for v in plate['original_polygon']+[plate['original_polygon'][0]]],fill='black',width=2);d.text((45,945),f"Total retained {plate['retained_percent']:.3f}% | outer retreat <= {plate['outer_retreat_upper_bound']:.3f} m | internal seam1.5 m where present",fill='black',font=small);im.save(R/'previews/final'/('proposed_plan_'+name.split('.')[-2]+'.png'))
for title,sec in A['sections'].items():
 im=Image.new('RGB',(1400,650),'white');d=ImageDraw.Draw(im);samples=[s for s in sec['samples'] if s['highest_source'] is not None];vals=[s['highest_source'] for s in samples]+[v['top'] for s in samples for v in s['proposed']];lo=min(vals)-3;hi=max(vals)+5;xy=lambda ss,zz:(90+(ss+20)*30,540-(zz-lo)/(hi-lo)*420)
 d.text((45,20),title+' / NUMERIC SECTION - NOT A MODEL',fill='black',font=font);d.text((45,58),'Black: measured highest source | Coloured: proposed 3 m plate | Breaks remain open; no vertical skirt',fill='black',font=small)
 if not any(s['proposed'] for s in samples):d.text((45,88),'Original rim slice is outside the retreated plate; see source688_interior section.',fill='#ad2033',font=small)
 for a,b in zip(samples,samples[1:]):
  if b['s']-a['s']>.05:continue
  d.line([xy(a['s'],a['highest_source']),xy(b['s'],b['highest_source'])],fill='black',width=2)
  for ap in a['proposed']:
   bp=next((q for q in b['proposed'] if q['id']==ap['id']),None)
   if bp:
    j=int(ap['id'].split('.')[-1])-1;d.polygon([xy(a['s'],ap['bottom']),xy(a['s'],ap['top']),xy(b['s'],bp['top']),xy(b['s'],bp['bottom'])],fill=colors[j])
 for k in range(6):
  zz=lo+(hi-lo)*k/5;pos=xy(-20,zz);d.text((5,pos[1]-8),f'{zz:.1f}',fill='black',font=small)
 for ss in [-20,-10,0,10,20]:d.text((xy(ss,lo)[0]-12,554),str(ss),fill='black',font=small)
 d.text((45,590),'Along section (m); World Z (m). Origin XY '+str([round(x,5) for x in sec['origin_xy']]),fill='black',font=small);im.save(R/'previews/final'/('section_'+title+'.png'))
im=Image.new('RGB',(1400,1060),'white');d=ImageDraw.Draw(im);d.text((45,20),'PROPOSED SUPPORT SECTIONS / Z relative to local source plane / NOT A MODEL',fill='black',font=font)
for i,p in enumerate([p for a in P['plates'].values() for p in a['parts']]):
 yy=85+i*235;d.text((45,yy),p['id']+' | each foot fully qualified against original source triangles',fill='black',font=small);d.rectangle((120,yy+45,650,yy+145),fill=colors[int(p['id'].split('.')[-1])-1],outline='#335577');d.rectangle((260,yy+145,540,yy+157),fill='#ae7b48',outline='#50351d');d.line((100,yy+159,700,yy+159),fill='black',width=3);d.text((740,yy+45),'Plate bottom +0.25 m / top +3.25 m',fill='black',font=small);d.text((740,yy+78),'Broad wedge: +0.005 to +0.25 m (0.245 m)',fill='black',font=small);d.text((740,yy+110),'Lower foot offset 0.005 m; future limit 0.02 m',fill='black',font=small);d.text((45,yy+179),'Foot widths/lengths: '+', '.join(f"{c['length']}x{c['width']} m" for c in p['feet']),fill='black',font=small);d.text((45,yy+204),'Numeric schematic: gap vertically exaggerated; exact world corners / source IDs in candidate_proposal_v2.json',fill='#555555',font=small)
im.save(R/'previews/support_sections.png');print('2 plan comparisons, 4 actual-source/proposed sections, 1 support schematic saved')
