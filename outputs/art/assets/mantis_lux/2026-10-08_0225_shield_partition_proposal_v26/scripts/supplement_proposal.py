from pathlib import Path
import json,math
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import nearest_points
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';load=lambda p:json.loads(p.read_text());P=load(R/'data/candidate_proposal_v2.json');A=load(R/'data/assessment_sections.json');D=load(B/'data/source_probe.json');G=load(R/'data/source_partitions.json');N=load(B/'data/neighbor_thickness.json');out={'adjacent_heights':{},'slit':{},'sections':{}}
def eq(v):
 a,b,c=np.array(v);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
def z(e,p):return float(e[0]*p[0]+e[1]*p[1]+e[2])
for name,plate in P['plates'].items():
 pool=[(t,Polygon([v[:2] for v in t['vertices']]),eq(t['vertices'])) for t in D[name]['source_pool']]
 for p in plate['parts']:
  poly=Polygon(p['geometry']['boundary'],p['geometry']['holes']);rows=[]
  for nn,nd in N.items():
   valid=[s for s in nd['samples'] if s['normal_thickness'] is not None and 2.5<=s['normal_thickness']<=2.8]
   if not valid:continue
   s=min(valid,key=lambda s:poly.distance(Point(s['xy'])));q=nearest_points(poly,Point(s['xy']))[0];xy=list(q.coords[0]);heights=[z(e,xy) for t,g,e in pool if g.buffer(1e-7).covers(q)]
   rows.append({'neighbor':nn,'plate_xy':xy,'neighbor_xy':s['xy'],'xy_gap':q.distance(Point(s['xy'])),'proposed_plate_top':max(heights)+3.25 if heights else None,'neighbor_top':s['top'][2],'top_difference':max(heights)+3.25-s['top'][2] if heights else None,'valid_paired_normal_thickness':s['normal_thickness'],'limitation':'Actual paired interior neighbor sample, not nearest actual edge or same XY point'})
  out['adjacent_heights'][p['id']]=rows
  for hole in p['geometry']['holes']:
   hp=Polygon(hole);rect=hp.minimum_rotated_rectangle;vs=list(rect.exterior.coords);lens=[math.dist(a,b) for a,b in zip(vs,vs[1:])];out['slit'][p['id']]={'area':hp.area,'bounding_length':max(lens),'bounding_width':min(lens),'boundary':hole,'status':'NOT READY TO FREEZE: retreat enlarged a measured micrometre-scale source-layer gap to long visible slot; explicit unresolved detail, not silently accepted as design intent','source_test':'data/internal_slit_diagnosis.json'}
 # Supplement exact interior seam across source688 and across region1/region2.
 if 'inner' not in name:continue
 dom=load(B/'data/visible_domains_v4_inner.json');grp=G[name]['regions'];candidates=[('source688_interior',[l for l in G[name]['adjacencies'] if not l['continuous'] and any(dom[k]['source']['triangle_index']==688 for k in [l['i'],l['j']])]),('lower_local_step',[l for l in G[name]['adjacencies'] if not l['continuous'] and ((l['i'] in grp[0]['domain_indices'] and l['j'] in grp[1]['domain_indices']) or (l['j'] in grp[0]['domain_indices'] and l['i'] in grp[1]['domain_indices']))])]
 for title,links in candidates:
  if not links:continue
  link=max(links,key=lambda l:math.dist(*l['xy']));a,b=[np.array(x) for x in link['xy']];u=(b-a)/np.linalg.norm(b-a);u=np.array([-u[1],u[0]]);origin=(a+b)/2;samples=[]
  for ss in np.linspace(-20,20,1001):
   xy=origin+u*ss;hit=sorted([(z(e,xy),t) for t,g,e in pool if g.buffer(1e-9).covers(Point(xy))],key=lambda h:-h[0]);r={'s':float(ss),'xy':xy.tolist(),'highest_source':hit[0][0] if hit else None,'source_triangle':hit[0][1]['triangle_index'] if hit else None,'proposed':[]}
   for p in plate['parts']:
    if not Polygon(p['geometry']['boundary'],p['geometry']['holes']).covers(Point(xy)):continue
    for sp in p['source_pieces']:
     if Polygon(sp['polygon']['boundary'],sp['polygon']['holes']).buffer(1e-8).covers(Point(xy)):r['proposed'].append({'id':p['id'],'bottom':z(sp['plane'],xy)+.25,'top':z(sp['plane'],xy)+3.25});break
   samples.append(r)
  out['sections']['inner_'+title]={'origin_xy':origin.tolist(),'direction_xy':u.tolist(),'samples':samples,'actual_boundary':link,'kind':'numeric source/proposed section; not model'}
(R/'data/supplement.json').write_text(json.dumps(out,indent=2));A['sections'].update(out['sections']);(R/'data/assessment_sections_complete.json').write_text(json.dumps(A,indent=2));print(json.dumps({'slit':out['slit'],'new_sections':list(out['sections']),'adjacent_pairs':sum(len(v) for v in out['adjacent_heights'].values())},indent=2))
