"""One finite read-only partition candidate from fixed actual source layer domains."""
from pathlib import Path
import json,math,hashlib
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
from shapely import set_precision
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23'
load=lambda n:json.loads((B/'data'/n).read_text());raw=load('source_probe.json');results={}

def parts(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for x in getattr(g,'geoms',[]) for p in parts(x)]
def z(e,p):return e[0]*p[0]+e[1]*p[1]+e[2]
def segments(d):
 rings=[d['polygon_xy']]+d['holes_xy'];out=[]
 for ring in rings:
  if ring[0]!=ring[-1]:ring=ring+[ring[0]]
  out.extend([(np.array(a),np.array(b)) for a,b in zip(ring,ring[1:]) if math.dist(a,b)>1e-7])
 return out

def common(s1,s2):
 a,b=s1;c,d=s2;v=b-a;ll=np.linalg.norm(v);u=v/ll
 if abs(np.cross(u,c-a))>2e-6 or abs(np.cross(u,d-a))>2e-6:return None
 p,q=sorted([np.dot(c-a,u),np.dot(d-a,u)]);lo=max(0,p);hi=min(ll,q)
 if hi-lo<.01:return None
 return a+lo*u,a+hi*u
for label in ['root','inner']:
 name='B14.shield.'+label+'.1';domains=load('visible_domains_v4_'+label+'.json');foot=Polygon(raw[name]['polygon_xy']);edges=[segments(d) for d in domains];parents=list(range(len(domains)));links=[]
 def find(i):
  while parents[i]!=i:i=parents[i]
  return i
 for i in range(len(domains)):
  for j in range(i+1,len(domains)):
   for a in edges[i]:
    for b in edges[j]:
     c=common(a,b)
     if c is None:continue
     dz=[z(domains[i]['plane_coefficients'],p)-z(domains[j]['plane_coefficients'],p) for p in c];continuous=max(abs(v) for v in dz)<=.02
     links.append({'i':i,'j':j,'xy':[p.tolist() for p in c],'signed_height_jumps':dz,'continuous':continuous})
     if continuous:parents[find(j)]=find(i)
 groups={}
 for i,d in enumerate(domains):groups.setdefault(find(i),[]).append(i)
 groups=sorted(groups.values(),key=lambda ids:-sum(domains[i]['projected_area'] for i in ids));gout=[]
 for num,ids in enumerate(groups):
  poly=unary_union([set_precision(Polygon(domains[i]['polygon_xy'],domains[i]['holes_xy']),1e-7) for i in ids]);gout.append({'id':label+'.region.'+str(num+1),'domain_indices':ids,'area':poly.area,'fraction':poly.area/foot.area,'polygons':[{'boundary':list(p.exterior.coords),'holes':[list(h.coords) for h in p.interiors]} for p in parts(poly)],'source_ids':sorted(set((domains[i]['source']['source_object'],domains[i]['source']['triangle_index']) for i in ids))})
 results[name]={'original_polygon':raw[name]['polygon_xy'],'original_area':foot.area,'adjacencies':links,'regions':gout,'candidate_rule':'One source-continuity grouping; no model; choose broad connected layers and explicit seam/retreat after measured group review'}
 fig,ax=plt.subplots(figsize=(10,7));colors=plt.cm.tab10.colors
 for n,g in enumerate(gout):
  for d in g['polygons']:
   xy=np.array(d['boundary']);ax.fill(xy[:,0],xy[:,1],alpha=.6,color=colors[n%10]);ax.plot(xy[:,0],xy[:,1],color=colors[n%10],lw=1)
  poly=unary_union([Polygon(d['boundary'],d['holes']) for d in g['polygons']]);pt=poly.representative_point();ax.text(pt.x,pt.y,f"{n+1}: {g['fraction']*100:.2f}%",ha='center',fontsize=9)
 for t in raw[name]['source_pool']:
  if t['source_object']=='hull.upper' and t['triangle_index'] in [159,688]:
   xy=np.array(t['vertices']);ax.plot(*np.vstack([xy[:,:2],xy[0,:2]]).T,'r-',lw=2);ax.text(xy[:,0].mean(),xy[:,1].mean(),str(t['triangle_index']),color='red')
 xy=np.array(list(foot.exterior.coords));ax.plot(xy[:,0],xy[:,1],'k--',lw=2);ax.set_aspect('equal');ax.set_title(label+' | MEASURED SOURCE LAYERS - NOT A MODEL');ax.set_xlabel('World X (m)');ax.set_ylabel('World Y (m)');fig.tight_layout();fig.savefig(R/'previews'/('source_layers_'+label+'.png'),dpi=140);plt.close(fig)
(R/'data/source_partitions.json').write_text(json.dumps(results,indent=2));print(json.dumps({n:[{'id':g['id'],'area':g['area'],'fraction':g['fraction'],'domains':len(g['domain_indices'])} for g in p['regions']] for n,p in results.items()},indent=2))
