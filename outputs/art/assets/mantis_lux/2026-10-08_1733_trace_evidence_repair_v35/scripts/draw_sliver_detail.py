from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import shape,box
from shapely.affinity import affine_transform
R=Path(__file__).resolve().parent.parent;D=json.loads((R/'data/incident_trace.json').read_text());p=D['world_xy'];edge=D['incident_cells'][0]['incident_edges'][0]['world_endpoints'];q=edge[0];dx,dy=q[0]-p[0],q[1]-p[1];ll=math.hypot(dx,dy);ux,uy=dx/ll,dy/ll;nx,ny=-uy,ux;transform=[ux,uy,nx,ny,-ux*p[0]-uy*p[1],-nx*p[0]-ny*p[1]]
def local(v):return (ux*(v[0]-p[0])+uy*(v[1]-p[1]),nx*(v[0]-p[0])+ny*(v[1]-p[1]))
font=lambda n:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',n);im=Image.new('RGB',(1500,950),'white');d=ImageDraw.Draw(im);L,T,W,H=100,160,1290,560;xlo,xhi,ylo,yhi=-16,19,-.00002,.00011;clip=box(xlo,ylo,xhi,yhi)
def xy(v):return (L+(v[0]-xlo)/(xhi-xlo)*W,T+H-(v[1]-ylo)/(yhi-ylo)*H)
def lines(g,col,width=2):
 if g.is_empty:return
 if g.geom_type=='Polygon':lines(g.boundary,col,width)
 elif g.geom_type in ['LineString','LinearRing']:d.line([xy(v) for v in g.coords],fill=col,width=width)
 else:
  for c in getattr(g,'geoms',[]):lines(c,col,width)
d.text((45,30),'Complete incident slivers: along-edge metres / across-edge micrometres',fill='#111111',font=font(27));d.text((45,80),'Unequal axis scales are for evidence readability only. No geometry or threshold is changed.',fill='#555555',font=font(20))
for i,c in enumerate(D['incident_cells']):
 g=affine_transform(shape(c['polygon']['geometry']),transform).intersection(clip);col=['#DF754B','#278FB7'][i];fill=['#F5D5C7','#C9E6F2'][i]
 if g.geom_type=='Polygon':d.polygon([xy(v) for v in g.exterior.coords],fill=fill)
 lines(g,col,3);rp=xy(local(c['representative_xy']));d.rectangle((rp[0]-5,rp[1]-5,rp[0]+5,rp[1]+5),fill=col);d.text((rp[0]-90,rp[1]+18),c['cell_id']+' representative',fill=col,font=font(16))
for g,col in [(D['root_domain']['geometry'],'#111111'),(D['snapped_root_domain']['geometry'],'#777777')]:lines(affine_transform(shape(g),transform).boundary.intersection(clip),col,2)
sources={q['index']:q for c in D['incident_cells'] for q in c['source_memberships']}
for i in [48,49]:lines(affine_transform(shape(sources[i]['approved_domain']['geometry']),transform).boundary.intersection(clip),'#8367A4',2)
n=xy((0,0));d.ellipse((n[0]-7,n[1]-7,n[0]+7,n[1]+7),fill='#C51626');d.text((n[0]+12,n[1]+5),'FAILED NODE',fill='#C51626',font=font(18));d.rectangle((L,T,L+W,T+H),outline='#888888',width=1)
for v in [-15,-10,-5,0,5,10,15]:x=xy((v,0))[0];d.text((x-12,T+H+15),str(v),fill='#333333',font=font(17))
for v in [0,25,50,75,100]:y=xy((0,v*1e-6))[1];d.text((35,y-10),str(v),fill='#333333',font=font(17))
d.text((L+450,T+H+48),'Along boundary from failed node (m)',fill='#333333',font=font(20));d.text((20,125),'Across (um)',fill='#333333',font=font(17));d.text((45,830),'Orange cell0020 selects field48 at its representative, then applies it at the red node 2.224m outside source48.',fill='#333333',font=font(20));d.text((45,866),'Black/grey: approved/snapped contour. Purple: source domains. Blue cell0021 selects field49. Both use nearest.',fill='#333333',font=font(19));out=R/'previews/final/sliver_detail.png';im.save(out);print(str(out))
