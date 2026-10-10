from pathlib import Path
import json,math,heapq
import numpy as np
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import triangulate
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';load=lambda p:json.loads(p.read_text());D=load(B/'data/source_probe.json');P=load(R/'data/candidate_proposal_v2.json');G=load(R/'data/source_partitions.json');A=load(B/'data/proposal_assessment.json');result={'status':'numeric assessment of proposed geometry only','parts':{},'sections':{}}
def parts(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for x in getattr(g,'geoms',[]) for p in parts(x)]
def eq(v):
 a,b,c=np.array(v);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
def z(e,p):return float(e[0]*p[0]+e[1]*p[1]+e[2])
for name,plate in P['plates'].items():
 pool=[(t,Polygon([q[:2] for q in t['vertices']]),eq(t['vertices'])) for t in D[name]['source_pool']]
 for p in plate['parts']:
  poly=Polygon(p['geometry']['boundary'],p['geometry']['holes']);fs=[Polygon(c['polygon_xy']) for c in p['feet']];maxsample=-1;maxupper=-1;worst=None;cells=0
  for x in np.arange(poly.bounds[0],poly.bounds[2],4):
   for y in np.arange(poly.bounds[1],poly.bounds[3],4):
    clip=poly.intersection(box(x,y,x+4,y+4))
    for q in parts(clip):
     if q.area<1e-10:continue
     c=q.representative_point();dist=sorted([(f.distance(c),i) for i,f in enumerate(fs)]);r=max(math.dist(c.coords[0],v) for v in q.exterior.coords);upper=dist[1][0]+r;cells+=1
     if dist[1][0]>maxsample:maxsample=dist[1][0];worst={'xy':list(c.coords[0]),'two_upper_interfaces':[p['feet'][i]['id'] for d,i in dist[:2]],'distances':[d for d,i in dist[:2]]}
     maxupper=max(maxupper,upper)
  # Vertex visibility graph gives two explicit connected routes around concavity/holes.
  boundary=[tuple(v) for v in poly.exterior.coords[:-1]]+[tuple(v) for h in poly.interiors for v in list(h.coords)[:-1]];nodes=boundary+[tuple(c['center']) for c in p['feet']];adj=[[] for _ in nodes];expanded=poly.buffer(1e-6)
  for i in range(len(nodes)):
   for j in range(i+1,len(nodes)):
    line=LineString([nodes[i],nodes[j]])
    if expanded.covers(line):adj[i].append((line.length,j));adj[j].append((line.length,i))
  routes=[]
  for start in range(len(boundary)):
   ds=[float('inf')]*len(nodes);prev=[None]*len(nodes);ds[start]=0;queue=[(0,start)]
   while queue:
    dd,u=heapq.heappop(queue)
    if dd>ds[u]:continue
    for cost,v in adj[u]:
     if dd+cost<ds[v]:ds[v]=dd+cost;prev[v]=u;heapq.heappush(queue,(ds[v],v))
   inds=sorted(range(len(p['feet'])),key=lambda i:ds[len(boundary)+i])[:2]
   for ii in inds:
    k=len(boundary)+ii;path=[]
    if math.isfinite(ds[k]):
     while k is not None:path.append(nodes[k]);k=prev[k]
     path=path[::-1]
    routes.append({'vertex':start,'upper_interface':p['feet'][ii]['id'],'length_m':ds[len(boundary)+ii] if path else None,'xy':path,'connected':bool(path)})
  overlaps=0;maxintrusion=-1e99
  for s in p['source_pieces']:
   sp=Polygon(s['polygon']['boundary'],s['polygon']['holes'])
   for t,tp,e in pool:
    inter=sp.intersection(tp);vv=[v for q in parts(inter) for v in q.exterior.coords]
    if not vv:continue
    overlaps+=1;maxintrusion=max(maxintrusion,max(z(e,v)-(z(s['plane'],v)+.25) for v in vv))
  result['parts'][p['id']]={'cell_count':cells,'cell_size_m':4,'largest_second_interface_distance_sample':maxsample,'largest_second_interface_distance_upper_bound':maxupper,'witness':worst,'bound_method':'Every clipped4m cell uses representative point plus maximum cell-vertex radius; second-nearest distance is1-Lipschitz. Covers all positive-area cells; Euclidean distance, not structural/geodesic span.','boundary_routes':routes,'missing_routes':sum(not q['connected'] for q in routes),'max_selected_boundary_route_length':max(q['length_m'] for q in routes if q['connected']),'full_affine_source_intersections':overlaps,'max_source_above_proposed_bottom_m':maxintrusion,'coverage_residue_m2':p['missing_area_from_source_piece_union'],'profile_scope':'All exported source pieces evaluated; numerical residual not filled or omitted from disclosure. No model pass.'}
 # Sections through named actual witnesses plus strongest other transition.
 tests=[];w=A['plates'][name]['worst_boundary_conflict'];a=np.array(w['query']['xy']);b=np.array(w['actual_source_obstacle_witness']['source_xy']);tests.append(('source_'+str(w['actual_source_obstacle_witness']['source_triangle']),a,(b-a)/np.linalg.norm(b-a)))
 non=[l for l in G[name]['adjacencies'] if not l['continuous']]
 if non:
  l=max(non,key=lambda l:max(abs(v) for v in l['signed_height_jumps']));a=np.array(l['xy'][0]);b=np.array(l['xy'][1]);u=(b-a)/np.linalg.norm(b-a);tests.append(('worst_step',.5*(a+b),np.array([-u[1],u[0]])))
 for title,origin,u in tests:
  samples=[]
  for s in np.linspace(-20,20,1001):
   xy=origin+u*s;hits=sorted([(z(e,xy),t) for t,tp,e in pool if tp.buffer(1e-9).covers(Point(xy))],key=lambda h:-h[0]);v={'s':float(s),'xy':xy.tolist(),'highest_source':hits[0][0] if hits else None,'source_triangle':hits[0][1]['triangle_index'] if hits else None,'proposed':[]}
   for p in plate['parts']:
    if not Polygon(p['geometry']['boundary'],p['geometry']['holes']).covers(Point(xy)):continue
    for sp in p['source_pieces']:
     if Polygon(sp['polygon']['boundary'],sp['polygon']['holes']).buffer(1e-8).covers(Point(xy)):
      v['proposed'].append({'id':p['id'],'bottom':z(sp['plane'],xy)+.25,'top':z(sp['plane'],xy)+3.25});break
   samples.append(v)
  result['sections'][name.split('.')[-2]+'_'+title]={'origin_xy':origin.tolist(),'direction_xy':u.tolist(),'samples':samples,'kind':'numeric section, source existing; colored plate profile proposed, no model'}
(R/'data/assessment_sections.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:{a:b for a,b in p.items() if a not in ['boundary_routes','witness']} for k,p in result['parts'].items()},indent=2))
