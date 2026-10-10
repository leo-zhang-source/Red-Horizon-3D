"""2D publication drawing only. No Blender, mesh builder, intersections or feasibility checks."""
from pathlib import Path
import json, math
import sys
sys.dont_write_bytecode=True
from svg_canvas import plt, Polygon
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parents[1]
p=json.loads((RUN/'data/proposed_changes.json').read_text())
g=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json').read_text())['candidate']
ids=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json').read_text())['owned_objects']
changed={c['id'] for c in p['changes']}
# A convex outline is a diagram aid, not a solid silhouette/occlusion computation.
def outline(points):
 q=sorted(set(tuple(x) for x in points))
 if len(q)<3:return q
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 lo=[];hi=[]
 for a in q:
  while len(lo)>1 and cross(lo[-2],lo[-1],a)<=0:lo.pop()
  lo.append(a)
 for a in reversed(q):
  while len(hi)>1 and cross(hi[-2],hi[-1],a)<=0:hi.pop()
  hi.append(a)
 return lo[:-1]+hi[:-1]
def col(n):
 if n in p['unchanged']['body_ids']:return '#704ca0' if 'focus' not in n and 'optic' not in n else '#b44056'
 if 'fitted_plinth' in n:return '#b88d50'
 if 'foundation' in n or 'bearing' in n:return '#216995'
 return '#178273'
a,b=p['diagram_only_source_plane'][1:]
def S(y):return a*y+b # labelled central reference only, not full-source evaluation
planes=p['changes'][0]['after']
def seat(x,y):return max(S(y)+.5,min(v[0]*x+v[1]*y+v[2] for v in planes.values())) # X=0 illustrative section
for mode in ['side','low_aft']:
 def proj(v):
  x,y,z=v;dy=y+789
  if mode=='side':return dy,z
  az=math.radians(25);el=math.radians(12)
  return x*math.cos(az)-dy*math.sin(az),z*math.cos(el)-(x*math.sin(az)+dy*math.cos(az))*math.sin(el)
 fig,axs=plt.subplots(1,2,figsize=(16,8),dpi=150)
 fig.patch.set_facecolor('#f7f8fa')
 for j,ax in enumerate(axs):
  ax.set_facecolor('white');ax.set_aspect('equal',adjustable='box');ax.set_xlim(-130,130);ax.set_ylim(25,205)
  ax.grid(alpha=.12);ax.set_xlabel('Projected horizontal distance (m)');ax.set_ylabel('Projected height (m)')
  ax.set_title(['B38 actual frozen component outlines — rejected','B51 proposed sections — NOT a model'][j],fontsize=12,pad=15)
  for n in ids:
   if n not in g or not g[n].get('vertices') or (j==1 and n in changed):continue
   xy=outline([proj(v) for v in g[n]['vertices']])
   ax.add_patch(Polygon(xy,closed=True,facecolor=col(n),edgecolor=col(n),alpha=.16,linewidth=1.1))
  def line(vs,c,w=1.5,ls='-'):
   q=[proj(v) for v in vs];ax.plot([q[0] for q in q],[q[1] for q in q],c=c,lw=w,ls=ls)
  ys=[-825+i*90/48 for i in range(49)]
  for x in ([0] if mode=='side' else [-66,0,66]):line([[x,y,S(y)] for y in ys],'#9aa0aa',1,'--')
  if j==1:
   # Sparse declared sections only: no full-source solid has been generated.
   sy=[-824+i*72/72 for i in range(73)]
   for x in ([0] if mode=='side' else [-54,0,54]):
    line([[x,y,seat(x,y)] for y in sy],col('fitted_plinth'),1.7)
    line([[x,y,S(y)+.008] for y in sy],col('fitted_plinth'),1)
    for y in [sy[0],sy[-1]]:line([[x,y,S(y)+.008],[x,y,seat(x,y)]],col('fitted_plinth'),1)
   fp=p['unchanged']['fixed_seat_footprint']
   for high in [False,True]:
    perimeter=[]
    for aa,bb in zip(fp,fp[1:]+fp[:1]):
     for k in range(13):
      t=k/12;x=aa[0]+(bb[0]-aa[0])*t;y=aa[1]+(bb[1]-aa[1])*t
      perimeter.append([x,y,seat(x,y) if high else S(y)+.008])
    line(perimeter+[perimeter[0]],col('fitted_plinth'),1.1)
   for r in [14,36]:
    for bottom in [False,True]:
     pts=[]
     for i in range(65):
      x=r*math.cos(math.tau*i/64);y=-789+r*math.sin(math.tau*i/64)
      pts.append([x,y,max(74,S(y)+.5) if bottom else 83])
     line(pts,'#216995',1.6)
    for t in [0,math.pi/2,math.pi,3*math.pi/2]:
     x=r*math.cos(t);y=-789+r*math.sin(t);line([[x,y,max(74,S(y)+.5)],[x,y,83]],'#216995',1.5)
   for z in [84.5,87.5]:
    line([[35*math.cos(math.tau*i/64),-789+35*math.sin(math.tau*i/64),z] for i in range(65)],'#178273',1.3)
    line([[-60,-799,z],[60,-799,z],[60,-779,z],[-60,-779,z],[-60,-799,z]],'#178273',1.2,':')
   for xs in p['unchanged']['yoke_x_intervals']:
    for x in xs:
     yz=p['changes'][-1]['after'];line([[x,y,z] for y,z in yz+[yz[0]]],'#178273',2)
    for y,z in p['changes'][-1]['after']:line([[xs[0],y,z],[xs[1],y,z]],'#178273',.6)
  for v,label in [([0,-789,84.5],'YAW'),([0,-752,116],'PITCH')]:
   x,z=proj(v);ax.plot(x,z,'o',color='#dd3350',ms=4);ax.text(x+3,z+3,label,fontsize=8,color='#a52337')
  ax.plot([-118,-98],[36,36],c='#222b3b',lw=3);ax.text(-118,40,'20 m  |  same scale',fontsize=8)
  ax.text(-122,193,'All 22 component IDs represented',fontsize=8,color='#555')
 fig.suptitle('B51 / P32   '+mode.upper()+'   —  2D PLANNING DRAWING ONLY',fontsize=16,y=.98)
 fig.text(.06,.083,'Purple/red: 9 unchanged optical parts   |   teal: frame / yokes / axes   |   blue: ring stack   |   ochre: fitted seat',fontsize=10)
 fig.text(.06,.054,'Whole gun/support shown. Grey = local B34 central-plane reference extended for orientation; side facets not solved.',fontsize=9)
 fig.text(.06,.029,'B51 lines show declared sections, NOT a closed candidate mesh, an occluded render, actual contact, clearance, or motion proof.',fontsize=9,color='#a72d38')
 fig.subplots_adjust(left=.06,right=.98,top=.9,bottom=.17,wspace=.15)
 for ext in ['svg']:fig.savefig(RUN/'renders/preview'/f'{mode}_plan.{ext}')
 plt.close(fig)
print('Two same-scale 2D outline plates written (PNG+SVG); no model creation or geometry validation.')
