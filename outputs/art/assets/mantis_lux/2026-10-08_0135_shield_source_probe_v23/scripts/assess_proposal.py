"""Separate numeric assessment from actual extracted triangles; no Blender or model writes."""
from pathlib import Path
import json,math,hashlib
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
load=lambda n:json.loads((R/'data'/n).read_text())
P=load('numeric_support_proposal_v4.json');D=load('source_probe.json');N=load('neighbor_thickness.json');out={'status':'numeric assessment; not C independence and no model acceptance','plates':{},'input_hashes':{}}
def eq(t):
 a,b,c=np.array(t['vertices']);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
def z(e,p):return float(e[0]*p[0]+e[1]*p[1]+e[2])
def polys(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polys(c)]
def lineparts(g):
 if g.is_empty:return []
 if g.geom_type in ('LineString','LinearRing'):return [g]
 return [p for c in getattr(g,'geoms',[]) for p in lineparts(c)]
for name,p in P['plates'].items():
 label=name.split('.')[-2];foot=Polygon(p['nominal_polygon']);raw=[]
 for t in D[name]['source_pool']:
  tp=Polygon([v[:2] for v in t['vertices']]);raw.append((t,tp,eq(t)))
 patches=[]
 for c in p['chosen_supports']:
  fp=Polygon(c['footprint_xy']);se=c['source_plane'];viol=[];intersections=0;maxdelta=-1e99;src=next(t for t,tp,e in raw if t['source_object']==c['source']['source_object'] and t['triangle_index']==c['source']['triangle_index']);sp=Polygon([v[:2] for v in src['vertices']]);missing=fp.difference(sp).area
  for t,tp,e in raw:
   g=fp.intersection(tp)
   if g.is_empty:continue
   intersections+=1
   vertices=[v for pp in polys(g) for v in pp.exterior.coords]
   if not vertices:continue
   md=max(z(e,v)-z(se,v) for v in vertices);maxdelta=max(md,maxdelta)
   if md>1e-6:viol.append({'source_object':t['source_object'],'triangle':t['triangle_index'],'positive_height_difference':md})
  patches.append({'id':c['support_id'],'source_triangle_world_vertices':src['vertices'],'source_polygon':c['source'],'foot_outside_original_source_triangle_area':missing,'full_patch_intersections_tested':intersections,'max_other_source_above_foot_plane_m':maxdelta,'above_source_violations':viol,'lower_offset_vertical_m':.005,'normal_distance_m':.005*abs(c['source']['normal'][2]),'original_source_winding_downward':c['source']['normal'][2]<0,'note':'Actual source winding retained. Future new support outward face normals must be independently checked; source winding is not flipped in source.'})
 rows=load('field_samples_v4_'+label+'.json');worst=max(rows,key=lambda r:r['bottom_clearance']);x=np.array(worst['xy']);witness=None
 for t,tp,e in raw:
  for pp in polys(tp.intersection(foot)):
   cc=list(pp.exterior.coords)
   for a,b in zip(cc,cc[1:]):
    a=np.array(a);b=np.array(b);length=np.linalg.norm(b-a)
    if length<1e-9:continue
    u=(b-a)/length;along=np.dot(x-a,u);perp=math.sqrt(max(0,np.dot(x-a,x-a)-along*along));m=(z(e,b)-z(e,a))/length;L=P['slope_limit'];v=length if m>=L else 0 if m<=-L else min(length,max(0,along+m*perp/math.sqrt(L*L-m*m)));q=a+u*v;value=z(e,q)-L*np.linalg.norm(x-q)+.25
    if witness is None or value>witness['required_bottom_z']:witness={'source_object':t['source_object'],'source_triangle':t['triangle_index'],'source_polygon':t['polygon_index'],'source_xy':q.tolist(),'source_z':z(e,q),'xy_distance':float(np.linalg.norm(x-q)),'required_bottom_z':float(value)}
 # Boundary comparisons use only actual paired neighbor thickness samples. No claim at unmeasured edge.
 adjacency=[]
 for r in rows:
  if r['kind']!='boundary':continue
  opts=[]
  for nn,nd in N.items():
   for s in nd['samples']:
    th=s['normal_thickness']
    if th is not None and 2.5<=th<=2.8 and s['normal_up'][2]>.2:opts.append((math.dist(r['xy'],s['xy']),nn,s))
  dist,nn,s=min(opts,key=lambda v:v[0]);adjacency.append({'plate_boundary_xy':r['xy'],'proposed_top_z':r['proposed_top_z'],'neighbor':nn,'neighbor_measured_top':s['top'],'neighbor_paired_normal_thickness':s['normal_thickness'],'xy_separation_m':dist,'height_difference_m':r['proposed_top_z']-s['top'][2]})
 # Two distinct selected support interfaces per sampled panel location. Full sample rows retain pair IDs.
 spans=[];supportshapes=[Polygon(c['footprint_xy']) for c in p['chosen_supports']]
 for r in rows:
  near=sorted([(shape.distance(Point(r['xy'])),i) for i,shape in enumerate(supportshapes)])[:2]
  spans.append({'xy':r['xy'],'two_interfaces':[p['chosen_supports'][i]['support_id'] for dd,i in near],'distance_to_interfaces_m':[dd for dd,i in near]})
 domains=load('visible_domains_v4_'+label+'.json');discontinuities=[]
 for i,a in enumerate(domains):
  pa=Polygon(a['polygon_xy'],a['holes_xy'])
  for b in domains[i+1:]:
   pb=Polygon(b['polygon_xy'],b['holes_xy']);shared=pa.boundary.intersection(pb.boundary)
   for ln in lineparts(shared):
    if ln.length<1e-6:continue
    pts=list(ln.coords);delta=[z(a['plane_coefficients'],v)-z(b['plane_coefficients'],v) for v in pts]
    if max(abs(v) for v in delta)>.02:discontinuities.append({'source_a':a['source'],'source_b':b['source'],'edge_xy':pts,'length_m':ln.length,'signed_height_jumps_m':delta})
 pairdist=[{'a':p['chosen_supports'][i]['support_id'],'b':p['chosen_supports'][j]['support_id'],'separation_m':a.distance(b),'overlap_area_m2':a.intersection(b).area} for i,a in enumerate(supportshapes) for j,b in enumerate(supportshapes) if j>i]
 out['plates'][name]={'patches':patches,'patch_pairs':pairdist,'worst_boundary_conflict':{'query':worst,'actual_source_obstacle_witness':witness,'conclusion':'Any continuous roof with proposed XY slope limit0.65 above this witness must be at least this high at the low edge. This conflict does not prove all other possible designs infeasible.'},'two_path_sample_max_second_distance_m':max(s['distance_to_interfaces_m'][1] for s in spans),'span_samples':spans,'span_status':'Unbuilt interfaces only; 2D convex-domain paths to two supports exist, but structural load capacity/actual upper joints/maximum full-domain span not certified. Not ready to freeze.','boundary_neighbor_comparisons':adjacency,'neighbor_comparison_scope':'Actual stable paired samples; XY distances disclosed. Not equal-position edge comparisons.','full_visible_domain_shared_discontinuities':discontinuities,'domain_scope':'1e-7m overlay grid; root numerical sliver and edge rounding residual remain disclosed; no watertight full-domain certificate'}
for k,v in load('inputs.json').items():
 h=hashlib.sha256((ROOT/v['path']).read_bytes()).hexdigest();out['input_hashes'][k]={'actual':h,'matches':h==v['sha256']};assert h==v['sha256']
(R/'data/proposal_assessment.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'inputs_unchanged':all(v['matches'] for v in out['input_hashes'].values()),'plates':{n:{'patch_count':len(p['patches']),'patch_source_violations':sum(len(c['above_source_violations']) for c in p['patches']),'patch_outside_area':sum(c['foot_outside_original_source_triangle_area'] for c in p['patches']),'minimum_patch_separation':min(c['separation_m'] for c in p['patch_pairs']),'worst':p['worst_boundary_conflict'],'max_second_support_distance':p['two_path_sample_max_second_distance_m'],'shared_discontinuous_edges':len(p['full_visible_domain_shared_discontinuities'])} for n,p in out['plates'].items()}},indent=2))
