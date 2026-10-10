"""SVG technical figure only, from frozen geometry and unbuilt numeric proposal."""
from deck_math import *
import html
OUT=RUN/'renders/preview';OUT.mkdir(parents=True,exist_ok=True);parts=[];stats={}
W,H=1440,1030;scale=3.55;top=170;zmax=218;ymin=-886
styles='font-family:Arial,"PingFang SC",sans-serif'
parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#faf9f6"/><style>text{{{styles};fill:#252835}} .note{{font-size:15px}} .label{{font-size:16px}} .tick{{font-size:12px;fill:#777}} </style>')
def txt(x,y,s,size=16,fill=None):parts.append(f'<text x="{x}" y="{y}" font-size="{size}"'+(f' fill="{fill}"' if fill else '')+'>'+html.escape(s)+'</text>')
txt(44,45,'主炮安装同尺度侧剖：l0 实际数据 / v2 未建模提案',28);txt(44,77,'P05 · 只读数值图，不是 Blender 渲染，不代表视觉或技术通过',18);txt(44,108,'坐标：横轴世界 Y（左=舰尾 −Y，右=舰首 +Y）；纵轴世界 Z。两图同尺度，中心截面 X=0。',16)
def xy(ox,y,z):return ox+(y-ymin)*scale,top+(zmax-z)*scale
def path(ox,polys,fill,stroke='#323442',dash=None,opacity=1):
 s=' '
 for poly in polys:
  if len(poly)<2:continue
  s+='M '+' L '.join('%.3f,%.3f'%xy(ox,y,z) for y,z in poly)+' Z '
 parts.append(f'<path d="{s}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="1.2" opacity="{opacity}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
def line(ox,pts,color='#323442',width=1,dash=None):
 s='M '+' L '.join('%.3f,%.3f'%xy(ox,y,z) for y,z in pts);parts.append(f'<path d="{s}" fill="none" stroke="{color}" stroke-width="{width}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
def section(d,x):
 segments=set();coords={}
 for f in d['triangles']:
  v=[d['vertices'][i] for i in f];hits=[]
  for a,b in zip(v,v[1:]+v[:1]):
   da,db=a[0]-x,b[0]-x
   if da*db<0:
    q=[a[i]+(b[i]-a[i])*da/(da-db) for i in [1,2]];key=tuple(round(i,3) for i in q);coords[key]=q;hits.append(key)
  if len(set(hits))==2:segments.add(tuple(sorted(set(hits))))
 adj={}
 for a,b in segments:adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
 assert all(len(v)==2 for v in adj.values()),(d['name'],x,'non-closed section')
 loops=[];pending=set(adj)
 while pending:
  cur=next(iter(pending));seq=[];prev=None
  while cur not in seq:
   seq.append(cur);pending.discard(cur);nxt=next(v for v in adj[cur] if v!=prev);prev,cur=cur,nxt
  loops.append([coords[k] for k in seq])
 return loops
def actual(ox,name,x=0,dz=0,fill='#9182a5',stroke='#625477',dash=None,opacity=1):
 loops=section(D['owned'][name],x);stats[name+'@'+str(x)]=len(loops);path(ox,[[[y,z+dz] for y,z in p] for p in loops],fill,stroke,dash,opacity)
def rect(ox,y0,y1,z0,z1,fill,stroke='#383b45'):path(ox,[[[y0,z0],[y1,z0],[y1,z1],[y0,z1]]],fill,stroke)
def ring(ox,cy,ri,ro,z0,z1,fill):
 rect(ox,cy-ro,cy-ri,z0,z1,fill);rect(ox,cy+ri,cy+ro,z0,z1,fill)
optics=['optical_hull','rear_collar','muzzle_armor','focus_bezel','focus_outer','focus_red','recessed_lens','inner_optic','dorsal_cap']
for ox,title,pred in [(72,'l0：实际已保存候选（视觉退回）',False),(792,'v2：数值提案（尚未建模 / 待 P·A 判断）',True)]:
 txt(ox,145,title,19)
 for y in [-880,-840,-800,-760,-720]:
  line(ox,[(y,35),(y,218)],'#e5e3e0');p=xy(ox,y,31);txt(p[0]-15,p[1],str(y),12)
 for z in [40,80,120,160,200]:
  line(ox,[(-886,z),(-709,z)],'#e5e3e0');p=xy(ox,-886,z);txt(p[0]-30,p[1]+4,str(z),12)
 # Actual center deck, valid on -825..-710; no invented deck over missing domain.
 deck=[]
 for i in range(231):
  y=-825+i*.5
  try:deck.append([y,height(0,y)[0]])
  except AssertionError:pass
 path(ox,[[[-825,35]]+deck+[[-710,35]]],'#e1ddd3','#8d877a');line(ox,deck,'#756f61',2.5)
 if not pred:
  for n,fill in [('fitted_plinth','#ab9ac2'),('foundation','#9182a5'),('bearing','#343e49'),('bearing_inlay','#ad9061')]:actual(ox,'B14.laser.'+n,fill=fill)
  actual(ox,'B21.laser.support.yaw_bridge',fill='#535f70')
  for n in ['B15.laser.support.fore_web.1','B15.laser.support.aft_web.1']:actual(ox,n,x=20,fill='#89919b',stroke='#596473',dash='6,4',opacity=.65)
 else:
  cy=-788;lower=[];upper=[]
  for i in range(601):
   y=-824+i*.1;r=abs(y-cy);src=height(0,y)[0];outer=24 if y>=cy else 36;t=max(0,min(1,(r-22)/(outer-22)));z=75.3*(1-t)+(src+2)*t;lower.append([y,src+.008]);upper.append([y,z])
  path(ox,[lower+list(reversed(upper))],'#bcabd3','#73578a')
  ring(ox,cy,9,22,75.3,77.3,'#9784b2');ring(ox,cy,9,20,77.3,79.5,'#343e49');ring(ox,cy,18,20,79.3,79.5,'#ad9061');rect(ox,cy-20,cy+20,79.5,87,'#536e86')
 # Yoke projected slice at X=55, explicitly off-center.
 actual(ox,'B14.laser.yoke.1',x=55,dz=-6 if pred else 0,fill='none',stroke='#28758e',dash='7,4',opacity=.95)
 # Main optical actual neutral central section, rigidly lowered in prediction.
 for n in optics:
  color='#a297b7' if n in ['optical_hull','rear_collar','muzzle_armor','dorsal_cap'] else '#d28475' if n in ['focus_red','inner_optic'] else '#938778'
  actual(ox,'B14.laser.'+n,x=.001,dz=-6 if pred else 0,fill=color,stroke='#635875',opacity=.8)
 if pred:
  line(ox,[(-824,48.749257),(-810,75.3)],'#b34c47',3)
  p=xy(ox,-880,62);txt(p[0],p[1],'尾斜面 62.2° / 升高 26.55 m',16);line(ox,[(-849,60),(-818,59)],'#b34c47',1.4)
  p=xy(ox,-880,48);txt(p[0],p[1],'局部厚度最高约 22.14 m',14)
  p=xy(ox,-867,211);txt(p[0],p[1],'九件炮体：共同下降 6 m，形状不变',14)
 else:
  p=xy(ox,-880,62);txt(p[0],p[1],'灰虚线：X=20 支颊投影',14)
  p=xy(ox,-875,211);txt(p[0],p[1],'旧独立支颊 / 水平环 / 横梁',14)
# Actual entrance is off the center plane; show data limits rather than a false section.
entry=D['context'];door=[entry[n]['bounds'] for n in ['ext.entry.jamb.-1','ext.entry.jamb.1','ext.entry.lintel']]
door_bounds=[[min(a[0][i] for a in door) for i in range(3)],[max(a[1][i] for a in door) for i in range(3)]]
# Notes below plots.
txt(44,859,'紫色实面＝X=0 中线实体剖面；青虚线＝X=55 U架截面投影（实际位于左右两侧）；灰虚线＝旧支颊非中线投影。',15)
txt(44,883,'固定座提案为真实源面上的连续实体；图不模拟灯光、材质遮挡或完整三维轮廓。62.2°尾斜面仍有高楔风险，供效果判断。',15)
txt(44,907,'供能仅预留孔径，未完成管线；图示不代表碰撞、连续扫掠或结构验收通过。来源：v21 l0 实际三角与 v24 parameters_v2。',14)
txt(44,945,'入口位置（实际门框包围范围）：X152.5..207.5，Y−817.5..−809.5，Z−19..12 m；原模型保持。',16)
txt(44,972,'入口在侧面 X≈180，且低于本图 Z35 下界，不在 X=0 剖面；因此不把它画成中线开口。范围不是完整入口净空验收。',15)
txt(44,998,'本图源面曲线仅显示 X=0、Y约−825..−710 的实际可查询甲板；截面以外的开口、遮挡与三维碰撞须另验。',15)
parts.append('</svg>');(OUT/'l0_vs_proposed_v2_section_r2.svg').write_text('\n'.join(parts));(RUN/'data/section_figure_provenance_r2.json').write_text(json.dumps({'source_geometry_sha':hashlib.sha256((RUN/'data/actual_geometry.json').read_bytes()).hexdigest(),'parameters_sha':hashlib.sha256((RUN/'data/parameters_v2.json').read_bytes()).hexdigest(),'section_loops':stats,'models_created':0,'note':'vector drawing only; original and prediction same3.55px/m; body sliceX.001 avoids coplanar edge ambiguity'},indent=2));print('SVG technical figure created; no model operation',len(parts),'elements')
