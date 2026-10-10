"""2D evidence figures from completed trace only; no numeric compiler execution."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import LineString,box
R=Path(__file__).resolve().parent.parent;D=json.loads((R/'data/incident_trace.json').read_text());assert D['status']=='expected_failed_assertion_reproduced_and_stopped';OUT=R/'previews/final';OUT.mkdir(parents=True,exist_ok=True);FONT='/System/Library/Fonts/Supplemental/Arial.ttf';font=lambda n:ImageFont.truetype(FONT,n);palette=['#E27045','#258DB7','#7A58B3','#329B6A','#C49932'];node=D['world_xy']
def polygons(g):
 typ=g['type'];c=g.get('coordinates',[])
 if typ=='Polygon':return [c]
 if typ=='MultiPolygon':return c
 if typ=='GeometryCollection':return [p for q in g['geometries'] for p in polygons(q)]
 return []
def draw_fig(name,title,bounds,micro=False):
 im=Image.new('RGB',(1500,1120),'white');d=ImageDraw.Draw(im);d.text((45,25),title,fill='#171717',font=font(28));d.text((45,68),'Frozen B30 event trace only / no model / no replacement algorithm tested',fill='#555555',font=font(18));x0,y0,x1,y1=bounds;L,T,W,H=65,140,1360,750;scale=min(W/(x1-x0),H/(y1-y0));cx=(x0+x1)/2;cy=(y0+y1)/2
 def xy(p):return (L+W/2+(p[0]-cx)*scale,T+H/2-(p[1]-cy)*scale)
 clipbox=box(cx-W/(2*scale),cy-H/(2*scale),cx+W/(2*scale),cy+H/(2*scale))
 def clipped_line(world,stroke,width):
  g=LineString(world).intersection(clipbox)
  if g.is_empty:return
  pieces=[g] if g.geom_type=='LineString' else list(getattr(g,'geoms',[]))
  for q in pieces:
   if q.geom_type=='LineString':d.line([xy(p) for p in q.coords],fill=stroke,width=width)
 def poly(g,stroke,width=2,fill=None):
  for pp in polygons(g):
   for k,ring in enumerate(pp):
    pts=[xy(p) for p in ring]
    if fill and k==0:d.polygon(pts,fill=fill)
    clipped_line(ring,stroke,width)
 poly(D['root_domain']['geometry'],'#222222',4)
 if micro:poly(D['snapped_root_domain']['geometry'],'#999999',3)
 sources={q['index']:q for c in D['incident_cells'] for q in c['source_memberships']}
 if not micro:
  for si,col in [(48,'#79A6C1'),(49,'#A292BD')]:
   if si in sources:poly(sources[si]['approved_domain']['geometry'],col,3)
 for i,c in enumerate(D['incident_cells']):
  col=palette[i%len(palette)];poly(c['polygon']['geometry'],col,2)
  for e in c['incident_edges']:clipped_line(e['world_endpoints'],col,4)
  rp=xy(c['representative_xy'])
  if L<=rp[0]<=L+W and T<=rp[1]<=T+H:
   d.rectangle([rp[0]-5,rp[1]-5,rp[0]+5,rp[1]+5],fill=col);d.text((rp[0]+8,rp[1]+6),c['cell_id'],fill=col,font=font(17))
 n=xy(node);d.ellipse((n[0]-7,n[1]-7,n[0]+7,n[1]+7),fill='#CC2020');d.text((n[0]+12,n[1]-30),'failed shared node',fill='#CC2020',font=font(18))
 d.rectangle((L,T,L+W,T+H),outline='#BBBBBB',width=1)
 for j in range(6):
  val=x0+(x1-x0)*j/5;px=xy((val,cy))[0];label=('%+.1f um'%((val-node[0])*1e6)) if micro else ('%.4f'%val);d.text((px-40,T+H+12),label,fill='#555555',font=font(14))
 d.text((L,T+H+42),'X offset from failed node' if micro else 'World X (m)',fill='#555555',font=font(16))
 for i,c in enumerate(D['incident_cells']):
  txt='%s: %s -> source %s; cell area %.9g m2; outside chosen source %.9g m2'%(c['cell_id'],c['selection_branch'],c['selected_source_index'],c['polygon']['area'],c['cell_area_outside_chosen_approved_domain']);d.text((45,975+i*26),txt,fill=palette[i%len(palette)],font=font(16))
 d.text((45,1090),'Black = approved outline; grey = snapped outline (micro view); blue/purple = source48/49 domains. Cell boundary colours are diagnostic.',fill='#333333',font=font(14));im.save(OUT/name)
x0,y0,x1,y1=D['root_domain']['bounds'];pad=15;draw_fig('root_context.png','Root source-field assignment: actual incident cells',(x0-pad,y0-pad,x1+pad,y1+pad));draw_fig('node_local.png','Failed node versus source domains / 6 m vertical window',(node[0]-3,node[1]-3,node[0]+3,node[1]+3));draw_fig('node_rounding.png','Contour and graph rounding / 240 micrometre vertical window',(node[0]-.00012,node[1]-.00012,node[0]+.00012,node[1]+.00012),True);print('Saved three 2D diagnostic evidence PNGs')
