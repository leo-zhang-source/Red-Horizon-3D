from pathlib import Path
import json,math,sys,html
sys.dont_write_bytecode=True
from proposal_geometry import *
D=json.loads((RUN/'data/full_actual_geometry.json').read_text());new=proposed(D);old={n:mesh_tri(D['current'][n]) for n in new}
W,H=1600,1060
colors={'body':'#bd642a','seat':'#8165a7','rotor':'#255b93','arm':'#13806e','bronze':'#bd9b42'}
def color(n):
 if n in P['body_ids']:return colors['body']
 if 'fitted_plinth' in n or 'foundation' in n:return colors['seat']
 if 'inlay' in n or 'trim' in n:return colors['bronze']
 if any(x in n for x in ['yoke','trunnion','axle']):return colors['arm']
 return colors['rotor']
def text(x,y,s,size=17,color='#273248'):return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>'
def section(tri,axis=0,value=.001):
 points=[]
 for a,b in zip(tri,tri[1:]+tri[:1]):
  u,v=a[axis]-value,b[axis]-value
  if abs(u)<1e-7:points.append(a)
  if u*v<0:points.append([a[k]+(b[k]-a[k])*u/(u-v) for k in range(3)])
 out=[]
 for p in points:
  if not any(math.dist(p,q)<1e-6 for q in out):out.append(p)
 return out if len(out)==2 else []
for kind in ['side','front','low_aft']:
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="100%" height="100%" fill="#f6f7fb"/>','<g font-family="Arial, PingFang SC, sans-serif">',text(32,38,'P12 单一数值布局 / '+kind+' / 不是模型渲染或效果通过',27),text(32,69,'左：B24失败模型真实几何；右：真实九炮体共同刚移＋明确参数的支承关系。所有炮体完整，不裁切高座风险。',18)]
 def project(p):
  x,y,z=p
  if kind=='side':return y+900,270-z
  if kind=='front':return x+150,270-z
  az=math.radians(25);el=math.radians(12);dy=y+750
  return x*math.cos(az)-dy*math.sin(az)+150,270-(z*math.cos(el)-(x*math.sin(az)+dy*math.cos(az))*math.sin(el))
 for idx,(title,parts) in enumerate([('B24 correction1 / 已失败',old),('B31 唯一提案 / 未建模',new)]):
  ox=38+idx*800;oy=134;scale=2.36
  svg+=[text(ox,112,title,24),f'<rect x="{ox}" y="{oy}" width="724" height="650" fill="white" stroke="#d6dce7"/>']
  def xy(p):a,b=project(p);return ox+8+a*scale,oy+5+b*scale
  def line(a,b,col,width=1,dash=''):
   x1,y1=xy(a);x2,y2=xy(b);return f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
  # True original source section/patch, kept as separate gray reference, never invented flat deck.
  if kind=='side':
   for d in D['source_deck'].values():
    for tri in mesh_tri(d):
     q=section(tri)
     if q and max(v[1] for v in q)>=-875 and min(v[1] for v in q)<=-625:
      # limit only hull reference, not gun geometry; actual line clipped to declared local Y interval.
      a,b=q
      for limit,keep in [(-875,1),(-625,-1)]:
       da=(a[1]-limit)*keep;db=(b[1]-limit)*keep
       if da<0 and db<0:q=[];break
       if da*db<0:
        t=da/(da-db);p=[a[k]+(b[k]-a[k])*t for k in range(3)]
        if da<0:a=p
        else:b=p
      if q:svg.append(line(a,b,'#7a8190',2))
  else:
   # Outline actual source under selected footprint; source height at each explicit boundary vertex, not flat.
   olddeck=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/actual_geometry.json').read_text())
   sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
   fp=P['fixed_seat']['footprint'];q=[[x,y,M.height(x,y)[0]] for x,y in fp]
   for a,b in zip(q,q[1:]+q[:1]):svg.append(line(a,b,'#8a8d96',2,'5 4'))
  # Union-like transparent part projections; no internal triangle edges. All parts explicitly projected.
  order=sorted(parts,key=lambda n:(0 if 'plinth' in n else 1 if 'foundation' in n else 2 if n not in P['body_ids'] else 3))
  for n in order:
   tris=parts[n];col=color(n)
   svg.append(f'<g fill="{col}" fill-opacity="0.15" stroke="none">')
   for t in tris:
    coords=[xy(v) for v in t];svg.append('<polygon points="'+' '.join(f'{x:.3f},{y:.3f}' for x,y in coords)+'"/>')
   svg.append('</g>')
   if kind=='side':
    cutx=54 if 'yoke.' in n else 35 if 'trunnion' in n else 64 if 'axle_cap' in n else 60.5 if 'trim' in n else .001
    for t in tris:
     q=section(t,value=cutx)
     if q:svg.append(line(q[0],q[1],col,1.7,'5 3' if cutx!=.001 else ''))
  # Axes, shared scale bar, and meaningful movement labels.
  center=[0,-788,79.5] if idx==0 else P['roots']['yaw'];pitch=[0,-736,130] if idx==0 else P['roots']['pitch']
  for p,label in [(center,'YAW'),(pitch,'PITCH')]:
   x,y=xy(p);svg.extend([f'<circle cx="{x}" cy="{y}" r="4" fill="#cb2f3e"/>',text(x+7,y-7,label,12,'#b32130')])
  y=812;svg.extend([f'<line x1="{ox+8}" y1="{y}" x2="{ox+8+50*scale}" y2="{y}" stroke="#26344d" stroke-width="3"/>',text(ox+8,y+25,'50 m / 两栏同尺度 2.36 px/m',15)])
  if idx==1:
   for j,s in enumerate(['固定座 156×157 m；回转外径 88 m；frame 128×88×6.5 m','炮体共同位移 Δ(0,+42,+42) m（相对B24），本形不变','尾坡 56.60°；座最大实体厚度 46.50 m —— 明确视觉风险']):svg.append(text(ox+8,868+j*25,s,16,'#923822' if j==2 else '#273248'))
  else:
   for j,s in enumerate(['原细颈：轴承外径40 m / frame宽120 m','此图使用固定B24真实几何，包括未修复铜圈重面','原图框/原灯视觉验收不由此二维投影替代']):svg.append(text(ox+8,868+j*25,s,16))
 svg+=[text(32,972,'颜色：橙＝九炮体；紫＝固定座；蓝＝回转层；绿＝支臂/耳轴；金＝铜饰。红点＝动作轴。',17),text(32,999,'侧图实线为X≈0真剖，支臂等虚线为标明X层剖面投影；前/低尾为半透明二维投影，显露遮挡关系，不是表面渲染。',16),text(32,1026,'原舰壳灰线为真实源局部参考；图外舰体未绘。未隐藏任何炮体/固定座；具体碰撞、源面和位姿结论以数据报告为准。',16),'</g></svg>']
 (RUN/'renders/preview'/f'{kind}_comparison.svg').write_text(''.join(svg),encoding='utf-8')
print('Three complete SVG numeric relationship diagrams written; no model/render operation.')
