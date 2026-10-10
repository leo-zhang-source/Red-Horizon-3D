from pathlib import Path
import json,math
from collections import Counter
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda n:json.loads((R/'data'/n).read_text());D=load('bridge_proposal_v3.json');C=load('bridge_check_v3.json');B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';raw=json.loads((B/'data/source_probe.json').read_text())['B14.shield.inner.1']['source_pool'];basis=D['basis'];u=np.array(basis['u']);v=np.array(basis['v']);L=basis['length'];W=basis['width'];xy=lambda t,w:(u*(basis['t0']+t)+v*(basis['w0']+w)).tolist();tw=lambda p:[float(np.dot(p,u))-basis['t0'],float(np.dot(p,v))-basis['w0']];z=lambda e,p:e[0]*p[0]+e[1]*p[1]+e[2]
def eq(vs):
 a,b,c=np.array(vs);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
pool=[(t,Polygon([q[:2] for q in t['vertices']]),eq(t['vertices'])) for t in raw];surfaces=[(s,Polygon([q[:2] for q in s['bottom_vertices']])) for s in D['surfaces']];local=Polygon(D['local_boundary']);edges=Counter();bad=[];verts={}
for s,p in surfaces:
 qs=s['local_tw']
 for i in range(3):
  aa=tuple(qs[i]);bb=tuple(qs[(i+1)%3]);edges[tuple(sorted([aa,bb]))]+=1
 for q,xyz in zip(qs,s['bottom_vertices']):verts.setdefault(tuple(q),[]).append(xyz[2])
 if p.area<=1e-12:bad.append(s['id'])
interior_open=[];boundary_edges=0
for (aa,bb),n in edges.items():
 if n!=1:continue
 side=any(abs(aa[k]-val)<1e-8 and abs(bb[k]-val)<1e-8 for k,val in [(0,0),(0,L),(1,0),(1,W)])
 if side:boundary_edges+=1
 else:interior_open.append([aa,bb])
union=unary_union([p for s,p in surfaces]);upperpolys=[p.intersection(local) for t,p,e in pool if t['source_object']=='hull.upper'];upperunion=unary_union(upperpolys);uppercap=max(r['gap_range'][1] for r in D['raw_source_intersections'] if r['source_object']=='hull.upper')
ST=STRtree([p for s,p in surfaces]);RT=STRtree([p for t,p,e in pool])
worsttw=tw(D['highest_gap_extrema']['worst']['worst_xy']);closesttw=tw(D['minimum_clearance_witness']['xy']);stations=[('start',0),('worst_gap',worsttw[0]),('minimum_clearance',closesttw[0]),('mid',L/2),('end',L)];sections={}
def sample(t,w):
 p=xy(t,w);point=Point(p);hits=sorted([(float(z(pool[int(i)][2],p)),pool[int(i)][0]) for i in RT.query(point) if pool[int(i)][1].covers(point)],key=lambda h:-h[0]);pro=[z(surfaces[int(i)][0]['bottom_plane'],p) for i in ST.query(point.buffer(1e-8)) if surfaces[int(i)][1].distance(point)<1e-8];return {'t':t,'w':w,'xy':p,'highest':hits[0][0] if hits else None,'layers':[{'z':h,'object':tr['source_object'],'triangle':tr['triangle_index'],'polygon':tr['polygon_index']} for h,tr in hits],'bottom':float(max(pro)) if pro else None,'top':float(max(pro)+3) if pro else None}
for label,t in stations:sections[label]={'kind':'transverse','station_t':t,'rows':[sample(t,float(w)) for w in np.linspace(0,W,401)]}
sections['longitudinal']={'kind':'longitudinal','rows':[sample(float(t),W/2) for t in np.linspace(0,L,1001)]}
sections['worst_microgap']={'kind':'micro_transverse','station_t':worsttw[0],'rows':[sample(worsttw[0],float(w)) for w in np.linspace(worsttw[1]-.0001,worsttw[1]+.0001,401)]}
# Source-layer domain longitudinal extents preserve entire-slot provenance, not midpoint inference.
layerstats=[]
for g in D['highest_source_domains']:
 pts=[tw(p) for p in g['boundary']];layerstats.append({'object':g['source']['source_object'],'triangle':g['source']['triangle_index'],'polygon':g['source']['polygon_index'],'area':g['area'],'t_extent':[min(p[0] for p in pts),max(p[0] for p in pts)],'w_extent':[min(p[1] for p in pts),max(p[1] for p in pts)],'world_boundary':g['boundary'],'original_triangle':g['source']['vertices']})
out={'numeric_patch_topology':{'triangle_count':len(surfaces),'vertex_count':len(verts),'boundary_edges':boundary_edges,'interior_open_edges':interior_open,'edge_incidence_over2':sum(n>2 for n in edges.values()),'degenerate_faces':bad,'max_shared_vertex_z_difference':max(max(h)-min(h) for h in verts.values()),'projected_missing_area':local.difference(union).area,'projected_outside_area':union.difference(local).area,'overlap_residue':sum(p.area for s,p in surfaces)-union.area,'meaning':'Piecewise affine numeric proposal only; future actual mesh still needs re-open/topology/self-intersection check'},'highest_gap_global_conservative_bound':{'backing_family':'all overlapping original hull.upper faces, including lower skin faces','family_union_missing_area':local.difference(upperunion).area,'max_gap_to_any_family_face':uppercap,'proof':'Actual highest exterior is no lower than any covering hull.upper face. Family covers whole region; bound valid even where diagnostic upper-domain overlay has numerical residue.'},'source_layer_full_extent':layerstats,'sections':sections,'section_notes':'Plots are illustrations; full-domain assertions come from polygon/3D clipping. Per-point all source layers retained. Both endpoints/worst/minimum/mid included.'}
(R/'data/metrics_sections_v3.json').write_text(json.dumps(out,indent=2));print(json.dumps({'numeric_patch_topology':out['numeric_patch_topology'],'highest_gap_global_conservative_bound':out['highest_gap_global_conservative_bound'],'highest_layer_domains':len(layerstats),'sections':list(sections)},indent=2))
