from pathlib import Path
import json,math,sys,html
sys.dont_write_bytecode=True
from proposal_geometry import *
D=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());new=proposed(D);old={n:mesh_tri(D['current'][n]) for n in new}
import importlib.util
sp=importlib.util.spec_from_file_location('prior_proposal',ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/scripts/proposal_geometry.py');prior=importlib.util.module_from_spec(sp);sp.loader.exec_module(prior);high=prior.proposed(D)
W,H=2400,1090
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
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="100%" height="100%" fill="#f6f7fb"/>','<g font-family="Arial, PingFang SC, sans-serif">',text(32,38,'P15 低侧唯一数值布局 / '+kind+' / 不是模型渲染或效果通过',27),text(32,69,'左B24 / 中B31失败提案 / 右B34低侧提案。完整炮体与支承同尺，半透明为关系图，不是模型渲染。',18)]
 def project(p):
  x,y,z=p
  if kind=='side':return y+900,270-z
  if kind=='front':return x+150,270-z
  az=math.radians(25);el=math.radians(12);dy=y+750
  return x*math.cos(az)-dy*math.sin(az)+150,270-(z*math.cos(el)-(x*math.sin(az)+dy*math.cos(az))*math.sin(el))
 for idx,(title,parts) in enumerate([('B24 correction1 / 已失败',old),('B31 高台提案 / 已失败',high),('B34 低侧提案 / 未建模',new)]):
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
  if idx==2:
   for ya in [-25,25]:
    a=math.radians(ya);q=[]
    for i in range(64):
     x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64);q.append([x*math.cos(a)-y*math.sin(a),-789+x*math.sin(a)+y*math.cos(a),84.5])
    for u,v in zip(q,q[1:]+q[:1]):svg.append(line(u,v,'#b02369',1.2,'4 3'))
   if kind=='side':svg.append(line([0,-825,35],[0,-825,96],'#b02369',1.5,'3 3'))
  # Axes, shared scale bar, and meaningful movement labels.
  center=[0,-788,79.5] if idx==0 else [0,-736,117] if idx==1 else P['roots']['yaw'];pitch=[0,-736,130] if idx==0 else [0,-704,157] if idx==1 else P['roots']['pitch']
  for p,label in [(center,'YAW'),(pitch,'PITCH')]:
   x,y=xy(p);svg.extend([f'<circle cx="{x}" cy="{y}" r="4" fill="#cb2f3e"/>',text(x+7,y-7,label,12,'#b32130')])
  y=812;svg.extend([f'<line x1="{ox+8}" y1="{y}" x2="{ox+8+50*scale}" y2="{y}" stroke="#26344d" stroke-width="3"/>',text(ox+8,y+25,'50 m / 三栏同尺度 2.36 px/m',15)])
  notes=[['原细颈：轴承外径40m / frame宽120m','九件中性最高182.5m；最大座厚22.141567m','失败B24只作比较界，不是认可模型'],['失败方案：156×157m固定座 / 最大厚46.50m','中性最高224.5m / 身体共同+42Y,+42Z','已确认保护脊线62对+铜条12对相交'],['132×72m足印；中性最高182.5m；最大座厚21.123793m','基础72m外径；实际接触59.615% / 后侧真悬臂40.385%','座脚/基础0越界；±25°旋转上托架实际越出源边3.632924m','后侧真悬臂及可见开口保留；模型放行待P/C与A范围判断']][idx]
  for j,s in enumerate(notes):svg.append(text(ox+8,868+j*25,s,16,'#923822' if j>=2 else '#273248'))
 svg+=[text(32,972,'颜色：橙炮体 / 紫固定座 / 蓝回转层 / 绿支臂耳轴 / 金铜饰 / 红点动作轴；右栏品红虚线＝±25°上托架边界。',17),text(32,999,'侧图实线为X≈0真剖，支臂等虚线为标明X层剖面投影；前/低尾为半透明二维投影，显露遮挡关系，不是表面渲染。',16),text(32,1026,'灰线为真实源局部参考（前/低尾为B34足印参考）；船体其余范围未绘。未裁炮体或座体；完整邻件/连续运动另见证据。',16),'</g></svg>']
 (RUN/'renders/preview'/f'{kind}_comparison.svg').write_text(''.join(svg),encoding='utf-8')
print('Three complete SVG numeric relationship diagrams written; no model/render operation.')
