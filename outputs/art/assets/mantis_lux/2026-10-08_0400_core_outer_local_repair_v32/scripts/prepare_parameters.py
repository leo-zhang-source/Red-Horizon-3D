"""P13 parameter preflight only: compute one bounded strip specification, no Blender/model file."""
import json,math,hashlib,collections,ast
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
refs=json.loads((R/'data/inputs.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x in refs:assert sha(ROOT/x['path'])==x['sha256']
a=json.loads((ROOT/refs[8]['path']).read_text());base=a['B14.core.base.05']['evaluated'];shoe=a['B16.core.contact.outer.1']['evaluated'];diag=json.loads((ROOT/refs[3]['path']).read_text());outerids=set(diag['proposed_outer_ids']);outer=[t for t in base['triangles'] if t['id'] in outerids];vs=base['vertices'];edges=collections.Counter()
for t in outer:
 for i,j in zip(t['v'],t['v'][1:]+t['v'][:1]):edges[tuple(sorted((i,j)))]+=1
boundary=[e for e,n in edges.items() if n==1];bids=set(v for e in boundary for v in e);ang=lambda i:math.atan2(vs[i][1]+67.5,vs[i][0]);inner=sorted([i for i in bids if math.hypot(vs[i][0],vs[i][1]+67.5)<185],key=ang);out=sorted(bids-set(inner),key=ang)
def norm(t):
 a,b,c=[np.array(vs[i]) for i in t];n=np.cross(b-a,c-a);return n/np.linalg.norm(n)
def angle(a,b):return math.degrees(math.acos(max(-1,min(1,float(a@b)))))
def triangle(i,j,side):return [inner[i],out[j],inner[i+1] if side==0 else out[j+1]]
# Dynamic minimax adjacent-normal path through a monotonic two-boundary strip.
states={(0,0,-1):(0.,0.,[])}
for depth in range(len(inner)+len(out)-2):
 for (i,j,last),(mx,energy,path) in list(states.items()):
  if i+j!=depth:continue
  for side in [0,1]:
   if (side==0 and i+1==len(inner)) or (side==1 and j+1==len(out)):continue
   t=triangle(i,j,side);n=norm(t)
   if n[2]<=0:continue
   turn=angle(norm(path[-1]),n) if path else 0;new=(max(mx,turn),energy+turn*turn,path+[t]);key=(i+(side==0),j+(side==1),side)
   if key not in states or new[:2]<states[key][:2]:states[key]=new
options=[v for (i,j,last),v in states.items() if i==len(inner)-1 and j==len(out)-1];best=min(options,key=lambda x:x[:2]);cap=best[2]
# Pure numeric clipping helpers, no Blender import/operation.
module=ast.parse((R/'scripts/read_utils.py').read_text());names={'cross','area','ccw','clip','interval','merged_intervals','union_analysis','height'};env={'AREA_EPS':1e-8,'XY_EPS':1e-4};exec(compile(ast.Module(body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'polygon_math','exec'),env);clip=env['clip'];area=env['area'];height=env['height'];ccw=env['ccw'];union=env['union_analysis']
caprec=[{'id':i,'v':t,'xyz':[vs[j] for j in t],'xy':ccw([vs[j][:2] for j in t])} for i,t in enumerate(cap)];oldarea=sum(area(t['xy']) for t in outer);newarea=sum(area(t['xy']) for t in caprec);cover=sum(area(clip(t['xy'],u['xy'])) for t in caprec for u in outer);uu=union([t['xy'] for t in caprec]);assert abs(oldarea-newarea)<1e-6 and abs(cover-oldarea)<1e-6 and not uu['overlaps'],(oldarea,newarea,cover)
delta=[]
for t in caprec:
 for u in outer:
  q=clip(t['xy'],u['xy'])
  if area(q)>1e-10:delta.extend(height(t,p)-height(u,p) for p in q)
# Minimal lower-only Z adaptation, no retessellation or new vertices, if full-area test is sufficient.
newshoe=[p[:] for p in shoe['vertices']];heights=[]
def source_z(p):
 hits=[]
 for t in caprec:
  aa,bb,cc=t['xyz'];den=env['cross'](aa,bb,cc);u=env['cross'](p,bb,cc)/den;v=env['cross'](aa,p,cc)/den
  if min(u,v,1-u-v)>=-1e-7:hits.append((height(t,p),t['id']))
 assert hits,p
 return max(hits)
for i in range(100):
 z,tid=source_z(newshoe[i]);newshoe[i][2]=float(np.float32(z+.005));heights.append({'old_vertex':i,'xy':newshoe[i][:2],'old_z':shoe['vertices'][i][2],'new_z':newshoe[i][2],'source_cap_triangle':tid})
newlow=[{'id':t['id'],'xyz':[newshoe[j] for j in t['v']],'xy':t['xy']} for t in shoe['triangles'] if t['role']=='lower'];cells=[]
for t in newlow:
 for u in caprec:
  q=clip(t['xy'],u['xy']);ar=area(q)
  if ar>1e-10:cells.append({'lower_triangle':t['id'],'base_cap_triangle':u['id'],'area':ar,'xy':q,'gap_vertices':[height(t,p)-height(u,p) for p in q]})
gaps=[x for c in cells for x in c['gap_vertices']];footarea=sum(area(t['xy']) for t in newlow);coverage=sum(c['area'] for c in cells);fullfoot={'area':footarea,'covered_area':coverage,'cells':cells,'gap_range':[min(gaps),max(gaps)],'nonpenetration_min_requirement':-.0001,'abs_gap_max_requirement':.02,'minimal_adaptation_sufficient':min(gaps)>=-.0001 and max(abs(x) for x in gaps)<=.02 and abs(footarea-coverage)<1e-6}
protectedpoly=[i for i in range(len(base['polygons'])) if i not in {t['polygon'] for t in outer}];used=set(j for i in protectedpoly for j in base['polygons'][i])|set(j for t in cap for j in t);mapping={i:j for j,i in enumerate(sorted(used))};basev=[vs[i] for i in sorted(used)];basefaces=[[mapping[j] for j in base['polygons'][i]] for i in protectedpoly]+[[mapping[j] for j in t] for t in cap]
params={'assignment':'P13_CORE_OUTER_LOCAL_REPAIR','method':'one coherent boundary-only radial strip, dynamic minimax adjacent-normal triangulation; original lower shoe topology retained and lower Z sampled against specified cap','source_scene_sha256':refs[0]['sha256'],'base':{'object':'B14.core.base.05','removed_original_polygon_ids':sorted({t['polygon'] for t in outer}),'old_outer_triangle_ids':sorted(outerids),'inner_boundary_original_vertex_ids':inner,'outer_boundary_original_vertex_ids':out,'original_boundary_edges':[list(e) for e in boundary],'protected_original_polygon_ids':protectedpoly,'original_to_new_vertex':mapping,'removed_unreferenced_outer_interior_vertex_ids':sorted(set(range(len(vs)))-used),'new_vertices_world':basev,'new_polygons':basefaces,'new_polygon_source_ids':protectedpoly+[None]*len(cap),'outer_new_polygon_indices':list(range(len(protectedpoly),len(basefaces))),'cap_original_vertex_triangles':cap,'new_interior_vertices':[],'boundary_additions':[]},'shoe':{'object':'B16.core.contact.outer.1','lower_vertex_Z_updates':heights,'new_vertices':[],'new_faces':[],'lower_tessellation_refinement':False,'all_original_XY_and_top100_199_exact':True,'new_vertices_world':newshoe,'new_polygons':shoe['polygons'],'incident_sidewall_polygon_ids':list(range(328,362))},'cap_surface_delta_range':[min(delta),max(delta)],'expected_normals':{'original_outer_max_degrees':33.6851200205778,'predicted_new_max_degrees':best[0],'numeric_goal_max_degrees':15.0,'numeric_goal_edges_over20':0,'justification':'reduce original needle faceting toward R3 outer14.454deg without flattening preserved macro knee; actual matched-light views remain mandatory'},'foot_preflight':{k:v for k,v in fullfoot.items() if k!='cells'},'no_extra_candidate_or_geometry_correction':True}
(R/'data/parameters.json').write_text(json.dumps(params,indent=2));(R/'data/foot_preflight_cells.json').write_text(json.dumps(fullfoot,indent=2));print(json.dumps({'cap_triangles':len(cap),'preserved_boundary_vertices':len(bids),'removed_unused_interior_vertices':len(params['base']['removed_unreferenced_outer_interior_vertex_ids']),'predicted_max_dihedral':best[0],'foot':params['foot_preflight'],'parameters_sha256':sha(R/'data/parameters.json')}));assert best[0]<=15 and fullfoot['minimal_adaptation_sufficient'],'Preflight fails; do not construct or change approved constraints'
