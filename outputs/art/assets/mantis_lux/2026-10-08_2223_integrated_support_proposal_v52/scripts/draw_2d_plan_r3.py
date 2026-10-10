"""SVG technical drafting of declared 2D sections only. No candidate 3D mesh, Blender, contact or visibility solver."""
from pathlib import Path
import json,math,html
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());B=Path(__file__).resolve().parents[1]
p=json.loads((B/'data/proposed_parameters.json').read_text());g=json.loads((R/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json').read_text())['candidate']
body=p['unchanged']['body_ids'];a=.4572270911429639;c=423.5043805274179;yc=(80.5-881.2836908722468)/1.005502953211931
S=lambda y:a*y+c
h=lambda t:0 if t<=0 else 1 if t>=1 else 3*t*t-2*t*t*t
base=lambda y:76.5+4*h((y+781)/8)
def top(x,y,version):
 s=S(y)
 if version<2:
  planes=p['old_B34_seat']['upper_planes'];drop=0 if version==0 else 6.5
  return max(s+.5,min(v[0]*x+v[1]*y+v[2]-drop for v in planes.values()))
 q=h((y+824)/(yc+824));wx=1-h((abs(x)-44)/22)
 gx=h((abs(x)-36)/6)*(1-h((abs(x)-48)/18));gy=h((y+805)/10)*(1-h((y+773)/21))
 return min(s+22.150,83,s+.5+q*wx*max(0,base(y)-s-.5)+2.5*gx*gy)
def hull(q):
 q=sorted(set(tuple(v) for v in q));lo=[];hi=[]
 cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 for v in q:
  while len(lo)>1 and cross(lo[-2],lo[-1],v)<=0:lo.pop()
  lo.append(v)
 for v in reversed(q):
  while len(hi)>1 and cross(hi[-2],hi[-1],v)<=0:hi.pop()
  hi.append(v)
 return lo[:-1]+hi[:-1]
def clip2(subject,boundary):
 q=subject[:]
 for a,b in zip(boundary,boundary[1:]+boundary[:1]):
  old=q;q=[]
  if not old:break
  side=lambda p:(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
  for p,r in zip(old,old[1:]+old[:1]):
   dp,dr=side(p),side(r)
   if dp>=0:q.append(p)
   if (dp<0)!=(dr<0):
    t=dp/(dp-dr);q.append((p[0]+t*(r[0]-p[0]),p[1]+t*(r[1]-p[1])))
 return q
E=hull([v[:2] for v in g['B21.laser.support.yaw_bridge']['vertices']])
P=hull([v[:2] for v in g['B14.laser.foundation']['vertices']])
for mode in ['side','low_aft']:
 W,H=2400,1100;out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="#f6f5f2"/><g font-family="Arial,sans-serif">']
 def txt(x,y,t,size=18,col='#313341'):out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
 txt(40,45,'B52 / P33 — INTEGRATED LOW SHOULDERS — '+mode.upper(),28)
 txt(40,77,'2D PLANNING • opaque face bands and declared sections • NOT a model render or actual contact/occlusion proof',20,'#9c3b40')
 def pr(v):
  x,y,z=v;dy=y+789
  if mode=='side':return dy,z
  az=math.radians(25);el=math.radians(12)
  return x*math.cos(az)-dy*math.sin(az),z*math.cos(el)-(x*math.sin(az)+dy*math.cos(az))*math.sin(el)
 for j in range(3):
  ox=35+j*790;oy=155;sc=3
  def xy(v):u,z=pr(v);return ox+(u+120)*sc,oy+(205-z)*sc
  def poly2(q,fill,stroke='#44434d',w=1.3):out.append('<polygon points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in q)+f'" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')
  def poly(vs,fill,stroke='#44434d',w=1.3):poly2([xy(v) for v in vs],fill,stroke,w)
  def line(vs,col='#343743',width=1.5,dash=''):out.append('<polyline points="'+' '.join('%.2f,%.2f'%xy(v) for v in vs)+f'" fill="none" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
  txt(ox,125,['B38  /  rejected actual-layout reference','B51  /  rejected four-plane proposal','B52  /  shoulder saddle proposal'][j],22)
  ys=[-824+i for i in range(73)]
  if mode=='side':
   poly([[0,y,S(y)] for y in [-850,-735]]+[[0,-735,25],[0,-850,25]],'#e3e2df','#9b9c9e')
   if j<2: prof=[top(0,y,j) for y in ys]
   else:prof=[top(44,y,j) for y in ys]
   poly([[0,y,z] for y,z in zip(ys,prof)]+[[0,y,S(y)+.008] for y in reversed(ys)],'#b6a2c0',w=2.0)
   if j==2:line([[0,y,top(0,y,j)] for y in ys],'#7c6988',1.2,'5 4')
  else:
   poly([[-75,-830,S(-830)],[75,-830,S(-830)],[75,-745,S(-745)],[-75,-745,S(-745)]],'#e5e3df','#aca9a6')
   # Draw only local 2D parameter-face patches directly to SVG; no mesh vertices/indices or 3D object are produced.
   patches=[]
   for iy in range(36):
    ya=-824+2*iy;yb=ya+2
    for ix in range(24):
     u=-1+ix/12;v=u+1/12
     width=lambda y:66-max(0,-812-y)-max(0,y+764)
     pts=[(u*width(ya),ya),(v*width(ya),ya),(v*width(yb),yb),(u*width(yb),yb)]
     # Sorting is drafting layer order only, not verified physical occlusion.
     depth=sum(x*.423-y*.906 for x,y in pts)/4
     mx=sum(x for x,y in pts)/4
     color='#b29cbe' if abs(mx)<36 else '#c0adcb' if abs(mx)<48 else '#a58caf'
     patches.append((depth,[[x,y,top(x,y,j)] for x,y in pts],color))
   for _,pts,color in sorted(patches,key=lambda q:q[0]):poly(pts,color,color,.25)
   for x in [-44,44]:line([[x,y,top(x,y,j)] for y in ys],'#7c6988',1)
  def bottom(y):return 80.5 if j==0 else max(74,S(y)+.5) if j==1 else base(y)
  if mode=='side':
   ry=[-825+i*72/80 for i in range(81)]
   poly([[0,y,83] for y in ry]+[[0,y,bottom(y)] for y in reversed(ry)],'#74768b','#454759',1.5)
  else:
   # Near outer ring wall: one opaque band with exact declared b(y), not a hidden-face computation.
   angles=[math.pi+i*math.pi/64 for i in range(65)]
   ring=lambda z:[[36*math.cos(t),-789+36*math.sin(t),z(-789+36*math.sin(t))] for t in angles]
   poly(ring(lambda y:83)+list(reversed(ring(bottom))),'#74768b','#454759',1.4)
   for rad,z in [(36,83),(35,84.5),(14,83)]:
    line([[rad*math.cos(math.tau*i/64),-789+rad*math.sin(math.tau*i/64),z] for i in range(65)],'#3f4353',1.2,'4 3' if rad==14 else '')
  if j==2:
   if mode=='side':
    poly([[0,y,top(44,y,j)] for y in ys]+[[0,y,S(y)+.008] for y in reversed(ys)],'#b6a2c0',w=1.5)
    # Opaque cross-slope bands clarify the shoulder surface instead of showing one flat triangular face.
    for xa,xb,fc in [(44,48,'#c3afd0'),(48,56,'#b099bf'),(56,66,'#9e87ae')]:
     poly([[0,y,top(xa,y,j)] for y in ys]+[[0,y,top(xb,y,j)] for y in reversed(ys)],fc,'#8b7699',.6)
    line([[0,y,top(0,y,j)] for y in ys],'#766181',.9,'5 4')
   else:
    # Foreground right shoulder only. Preserve the central rear opening in the drawing.
    for _,pts,color in sorted(patches,key=lambda q:q[0]):
     if all(v[0]>=36 for v in pts):poly(pts,color,color,.25)
    line([[44,y,top(44,y,j)] for y in ys],'#7c6988',1.2)
  # Frame on top: section outline. B52 outside core is only transverse bar, not full ellipse.
  if mode=='side':poly([[0,-821,84.5],[0,-757,84.5],[0,-757,87.5],[0,-821,87.5]],'#595e6a')
  elif j==0:
   poly([[64*math.cos(math.tau*i/64),-789+32*math.sin(math.tau*i/64),87.5] for i in range(64)],'#626878')
  else:
   poly([[-60,-799,87.5],[60,-799,87.5],[60,-779,87.5],[-60,-779,87.5]],'#626878')
   if j==2:
    cap=clip2(E,P)
    poly([[x,y,87.5] for x,y in cap],'#626878','#3e4351',1.4)
   else:
    line([[35*math.cos(math.tau*i/64),-789+35*math.sin(math.tau*i/64),87.5] for i in range(65)],'#3e4351',1.5)
  yz=p['old_B34']['yokes']['yz_profile'] if j==0 else p['yoke_yz_profile']
  def arm(side):
   x=60*side;poly([[x,y,z] for y,z in yz],'#617b7c','#364a4a',1.8)
  if mode=='low_aft':
   arm(-1)
   for n in ['B14.laser.trunnion.-1','B14.laser.yoke_trim.-1','B14.laser.axle_cap.-1']:
    poly2(hull([xy(v) for v in g[n]['vertices']]),'#b4a08b' if 'cap' in n else '#536769','#404849',1.2)
  # Unchanged optical components: frozen world points, flat projected outlines with drafting layer order.
  for n in [body[i] for i in [0,1,8,2,3,4,5,7,6]]:
   fill='#827990'
   if n.endswith('muzzle_armor'):fill='#a495b0'
   if n.endswith('focus_bezel') or n.endswith('focus_outer'):fill='#ae987e'
   if n.endswith('focus_red'):fill='#d17172'
   if n.endswith('recessed_lens') or n.endswith('inner_optic'):fill='#874e66'
   if n.endswith('dorsal_cap'):fill='#b4a7bf'
   poly2(hull([xy(v) for v in g[n]['vertices']]),fill,'#534c60',1.3)
  arm(1)
  for n in ['B14.laser.trunnion.1','B14.laser.yoke_trim.1','B14.laser.axle_cap.1']:
   poly2(hull([xy(v) for v in g[n]['vertices']]),'#b4a08b' if 'cap' in n else '#536769','#404849',1.2)
  if j==2:
   # Target labels identify design intention, not actual visibility confirmation.
   q=xy([0,-816,67]);out.append(f'<path d="M{ox+30},740 L{q[0]:.1f},{q[1]:.1f}" fill="none" stroke="#a24542" stroke-width="1.2"/>');txt(ox+5,766,'Rear opening intended; continuity unverified',16,'#963d3d')
   txt(ox+5,795,'Solid bands: shoulder / ring / arm faces',16)
   txt(ox+5,822,'Curved shoulders replace the four-plane top',16)
  else:
   txt(ox+5,766,'Large straight wedge + separate ring remains',16,'#963d3d')
   txt(ox+5,795,'Frozen failure reference; not accepted',16)
  out.append(f'<line x1="{ox+20}" y1="850" x2="{ox+80}" y2="850" stroke="#34343a" stroke-width="3"/>');txt(ox+20,876,'20 m  /  all panels 3 px per m',16)
 txt(40,945,'Unchanged gun installation and axis caps in all panels. Colours distinguish face regions; no material/lighting change is proposed.',18)
 txt(40,977,'Grey hull uses the original central reference plane for drafting only. Side-source facets, physical occlusion, intersections and motion are NOT solved.',18)
 txt(40,1009,'Dashed internal lines are limited references; opaque main faces cannot certify actual inner-hole or rear-gap visibility. Use approved future original-light views.',18)
 txt(40,1051,'B52: exact T / b / frame-domain definitions and all interface targets are in PROPOSAL.md + proposed_parameters.json. No Blender, model or new solid built.',18,'#9c3b40')
 out.append('</g></svg>');(B/'renders/preview'/f'{mode}_integrated_plan.svg').write_text(''.join(out))
print('Two SVG planning plates authored with opaque declared-section bands; no new 3D object or actual geometry proof.')
