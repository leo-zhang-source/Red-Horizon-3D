"""Full-domain actual-sector06 diagnosis from registered extraction; no model or inherited05 measurements."""
import json,math,ast,collections,hashlib
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
A=json.loads((R/'data/actual_sector06.json').read_text());E=json.loads((R/'data/extraction_summary.json').read_text());base=A['B14.core.base.06']['evaluated'];carrier=A['B16.core.contact.carrier.06']['evaluated'];back=A['B16.core.band_backing.06']['evaluated'];hull=A['hull.upper']['evaluated'];root=[row[3] for row in E['root_world']][:3]
module=ast.parse((R/'scripts/read_utils.py').read_text());wanted={'cross','area','ccw','clip','interval','merged_intervals','union_analysis','height'};env={'AREA_EPS':1e-8,'XY_EPS':1e-4};exec(compile(ast.Module(body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in wanted],type_ignores=[]),'pure_polygon_helpers','exec'),env);clip,area,union,height=[env[k] for k in ['clip','area','union_analysis','height']]
def stats(g):
 ts=g['triangles'];edges=collections.defaultdict(list);dup=set();duplicates=[]
 for t in ts:
  key=tuple(sorted(tuple(p) for p in t['xyz']))
  if key in dup:duplicates.append(t['id'])
  dup.add(key)
  for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):edges[tuple(sorted((a,b)))].append({'triangle':t['id'],'direction':[a,b]})
 non=[{'v':list(k),'xyz':[g['vertices'][i] for i in k],'uses':v} for k,v in edges.items() if len(v)!=2];wrong=[{'v':list(k),'uses':v} for k,v in edges.items() if len(v)==2 and v[0]['direction']!=list(reversed(v[1]['direction']))];vv=np.array(g['vertices']);ref=vv[0];volume=sum(float((np.array(t['xyz'][0])-ref)@np.cross(np.array(t['xyz'][1])-ref,np.array(t['xyz'][2])-ref))/6 for t in ts)
 return {'vertices':len(vv),'polygons':len(g['polygons']),'triangles':len(ts),'roles':{k:sum(t['role']==k for t in ts) for k in ['upper','lower','vertical']},'bounds':[vv.min(axis=0).tolist(),vv.max(axis=0).tolist()],'nonmanifold_edges':non,'inconsistent_orientation':wrong,'degenerate_triangles':[t['id'] for t in ts if t['area3d']<1e-8],'duplicate_triangles':duplicates,'signed_volume':volume,'volume_valid_closed_solid':not non and not wrong and not duplicates,'materials':sorted(set(p['material'] for p in g['polygon_properties'])),'smooth_polygons':sum(p['smooth'] for p in g['polygon_properties']),'custom_normals':g['has_custom_normals'],'modifiers':g['modifiers']}
def surface(groups,source,reverse=False):
 cells=[]
 for a in groups:
  for b in source:
   q=clip(a['xy'],b['xy']);ar=area(q)
   if ar>1e-10:cells.append({'target_triangle':a['id'],'target_polygon':a['polygon'],'source_triangle':b['id'],'source_polygon':b['polygon'],'xy':q,'area':ar,'signed_gaps':[height(b,p)-height(a,p) if reverse else height(a,p)-height(b,p) for p in q]})
 vals=[v for c in cells for v in c['signed_gaps']];project=union([t['xy'] for t in groups]);sourceclips=union([c['xy'] for c in cells]);return {'cells':cells,'gap_range':[min(vals),max(vals)] if vals else None,'target_projected_union_area':project['union_area'],'target_triangle_area_sum':sum(area(t['xy']) for t in groups),'target_projection_overlaps':project['overlaps'],'source_clip_union_area':sourceclips['union_area'],'source_clip_area_sum':sum(c['area'] for c in cells),'source_clip_overlaps':sourceclips['overlaps'],'source_triangle_ids':sorted(set(c['source_triangle'] for c in cells)),'source_polygon_ids':sorted(set(c['source_polygon'] for c in cells)),'cells_abs_gap_above02':sum(any(abs(v)>.02 for v in c['signed_gaps']) for c in cells),'cells_gap_below_minus0001':sum(min(c['signed_gaps'])<-.0001 for c in cells),'no_source_area':max(0,project['union_area']-sourceclips['union_area'])}
cz=max(p[2] for p in carrier['vertices']);ctop=[t for t in carrier['triangles'] if all(abs(p[2]-cz)<=1e-4 for p in t['xyz'])];clow=[t for t in carrier['triangles'] if max(p[2] for p in t['xyz'])<cz-1e-4];cother=[t for t in carrier['triangles'] if t not in ctop and t not in clow];bup=[t for t in base['triangles'] if t['role']=='upper'];blow=[t for t in base['triangles'] if t['role']=='lower'];backlow=[t for t in back['triangles'] if t['role']=='lower'];hup=[t for t in hull['triangles'] if t['role']=='upper']
relations={'carrier_intended_lower_to_base06':surface(clow,bup),'carrier_top_to_backing06':surface(ctop,backlow,True),'carrier_top_footprint_to_base06':surface(ctop,bup),'base06_bottom_to_hull_upper':surface(blow,hup)}
# Explicit missing/duplicate lower-domain checks against each actual top cap triangle.
domain=[]
for t in ctop:
 polys=[clip(t['xy'],u['xy']) for u in clow];polys=[p for p in polys if area(p)>1e-12];a=union(polys,t['xy']) if polys else {'union_area':0,'overlaps':[],'hole_intervals':['whole_top_triangle_missing']};domain.append({'top_triangle':t['id'],'area':area(t['xy']),'bottom_union_area':a['union_area'],'hole_intervals':a.get('hole_intervals',[]),'overlaps':a['overlaps']})
# Actual carrier nominal top boundary, lower boundary and geometric-normal conflicts.
def boundary(g,ts):
 e=collections.defaultdict(list)
 for t in ts:
  for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):e[tuple(sorted((a,b)))].append(t['id'])
 return [{'v':list(k),'xyz':[g['vertices'][i] for i in k],'triangles':v} for k,v in e.items() if len(v)==1]
# Normal jumps: explicit diagnostic r178 split, with all actual knee edge coordinates retained.
rad=lambda p:math.hypot(p[0]-root[0],p[1]-root[1]);bedges=collections.defaultdict(list)
for t in bup:
 for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):bedges[tuple(sorted((a,b)))].append(t)
normalrows=[]
for edge,ts in bedges.items():
 if len(ts)!=2:continue
 ns=[np.array(t['normal']) for t in ts];angle=math.degrees(math.acos(max(-1,min(1,float(ns[0]@ns[1])))));bands=['inner' if rad([sum(p[k] for p in t['xyz'])/3 for k in range(3)])<178 else 'outer' for t in ts];normalrows.append({'edge':list(edge),'xyz':[base['vertices'][i] for i in edge],'triangle_ids':[t['id'] for t in ts],'angle':angle,'bands':bands})
normals={k:{'count':sum(x['bands']==[k,k] for x in normalrows),'max':max([x['angle'] for x in normalrows if x['bands']==[k,k]] or [0]),'over20':sum(x['bands']==[k,k] and x['angle']>20 for x in normalrows)} for k in ['inner','outer']};normals['knee_edges']=[x for x in normalrows if x['bands'][0]!=x['bands'][1]];normals['all_edges']=normalrows;normals['actual_upper_radius_buckets']=dict(collections.Counter(round(rad(p),1) for t in bup for p in t['xyz']));normals['diagnostic_split_radius']=178;normals['note']='Radius split is analysis only; actual mixed-band edge positions/heights show whether it coincides with real macro knee. Not an authorization or imported05measurement.'
# Accepted adjacency: actual coordinate coincidences and strict AABB separation lower bounds, no assumed symmetry.
adj=[]
for n in ['B14.core.base.05','B16.core.contact.outer.1','B16.core.contact.carrier.05']:
 gg=A[n]['evaluated'];v=np.array(gg['vertices']);w=np.array(base['vertices']);axisgap=np.maximum(np.maximum(w.min(0)-v.max(0),v.min(0)-w.max(0)),0);shared=set(tuple(p) for p in gg['vertices'])&set(tuple(p) for p in base['vertices']);adj.append({'accepted_object':n,'base06_bbox_axis_gap':axisgap.tolist(),'bbox_distance_lower_bound':float(np.linalg.norm(axisgap)),'exact_common_vertices':sorted(shared),'note':'Bounds lower bound, not exact mesh-to-mesh distance; pair audit separately tests overlap candidates'})
summary={'primary':{g['object']:stats(g) for g in [base,carrier,back]},'carrier_domain':{'top_z':cz,'top_triangle_ids':[t['id'] for t in ctop],'intended_lower_triangle_ids':[t['id'] for t in clow],'other_triangle_ids':[t['id'] for t in cother],'inverted_intended_lower_triangle_ids':[t['id'] for t in clow if t['normal_z']>=0],'top_boundary':boundary(carrier,ctop),'intended_lower_boundary':boundary(carrier,clow),'top_cell_lower_coverage':domain},'relations':{k:{x:y for x,y in v.items() if x!='cells'} for k,v in relations.items()},'base_normal_variation':normals,'accepted_adjacency':adj,'source_actual_geometry_sha256':hashlib.sha256((R/'data/actual_sector06.json').read_bytes()).hexdigest(),'new_model_count':0}
(R/'data/domain_relations.json').write_text(json.dumps(relations,indent=2));(R/'data/diagnosis.json').write_text(json.dumps(summary,indent=2));print(json.dumps({'topology':{n:{k:v for k,v in x.items() if k in ['vertices','polygons','triangles','roles','signed_volume','volume_valid_closed_solid']}|{'nonmanifold_count':len(x['nonmanifold_edges']),'wrong_orientation':len(x['inconsistent_orientation'])} for n,x in summary['primary'].items()},'carrier_domain':{k:len(v) if isinstance(v,list) else v for k,v in summary['carrier_domain'].items() if k!='top_cell_lower_coverage'},'relations':{k:{x:y for x,y in v.items() if x in ['gap_range','target_projected_union_area','source_clip_union_area','no_source_area','cells_abs_gap_above02','cells_gap_below_minus0001']} for k,v in summary['relations'].items()},'normals':{k:v for k,v in normals.items() if k in ['inner','outer']},'adjacency':adj}))
