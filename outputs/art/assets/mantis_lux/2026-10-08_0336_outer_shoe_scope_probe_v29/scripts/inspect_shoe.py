"""P10 registered read-only actual shoe/interface extraction. No model mutation or save."""
import sys,time,resource,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from read_utils import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;start=time.monotonic();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
refs=json.loads((R/'data/inputs.json').read_text())
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
source=next(x for x in refs if x['path'].endswith('.blend'));p=ROOT/source['path'];bpy.ops.wm.open_mainfile(filepath=str(p));before=scene_snapshot();assert len(before['objects'])==1943
names=['B16.core.contact.outer.1','B14.core.base.05','B14.core.brace.0']
def extract(o,ev):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if ev else o;m=eo.to_mesh() if ev else o.data;m.calc_loop_triangles()
 g={'object':o.name,'evaluated':ev,'local_vertices':[list(v.co) for v in m.vertices],'vertices':[list(eo.matrix_world@v.co) for v in m.vertices],'polygons':[list(f.vertices) for f in m.polygons],'polygon_properties':[{'id':f.index,'smooth':f.use_smooth,'material':f.material_index,'normal_local':list(f.normal)} for f in m.polygons],'triangles':[{'id':j,'polygon':t.polygon_index,'v':list(t.vertices)} for j,t in enumerate(m.loop_triangles)],'world_matrix':[list(x) for x in o.matrix_world],'basis_matrix':[list(x) for x in o.matrix_basis],'parent':o.parent.name if o.parent else None,'props':{k:str(v) for k,v in o.items()},'modifiers':[{'name':m.name,'type':m.type,'show_render':m.show_render,'show_viewport':m.show_viewport} for m in o.modifiers],'materials':[node_record(m) if m else None for m in o.data.materials]}
 g['triangles']=tri_records(g)
 if ev:eo.to_mesh_clear()
 return g
actual={n:{'raw':extract(bpy.data.objects[n],False),'evaluated':extract(bpy.data.objects[n],True)} for n in names};shoe=actual[names[0]]['evaluated'];tris=shoe['triangles'];groups={k:[t for t in tris if t['role']==k] for k in ['upper','lower','vertical']};verts={k:sorted(set(i for t in v for i in t['v'])) for k,v in groups.items()}
edgefaces=collections.defaultdict(list)
for t in tris:
 for u,v in zip(t['v'],t['v'][1:]+t['v'][:1]):edgefaces[tuple(sorted((u,v)))].append(t['id'])
def perimeter(group):
 ids={t['id'] for t in group};out=[]
 for e,ids2 in edgefaces.items():
  hit=[i for i in ids2 if i in ids]
  if len(hit)==1:out.append({'v':list(e),'xyz':[shoe['vertices'][i] for i in e],'surface_triangle':hit[0],'incident_triangle_ids':ids2,'incident_roles':[tris[i]['role'] for i in ids2]})
 return out
lowper=perimeter(groups['lower']);upperper=perimeter(groups['upper']);old=json.loads((ROOT/refs[2]['path']).read_text());oldmap={t['id']:t['xyz'] for t in old['actual_a4_downward_triangles']};newmap={t['id']:t['xyz'] for t in groups['lower']};oldedges={tuple(sorted(tuple(x) for x in e)) for e in old['bottom_perimeter_edges']};newedges={tuple(sorted(tuple(x) for x in e['xyz'])) for e in lowper}
classification={'triangle_ids':{k:[t['id'] for t in v] for k,v in groups.items()},'polygon_ids':{k:sorted(set(t['polygon'] for t in v)) for k,v in groups.items()},'vertex_ids':verts,'lower_perimeter':lowper,'upper_perimeter':upperper,'top_bottom_shared_vertex_ids':sorted(set(verts['upper'])&set(verts['lower'])),'sidewall_mapping':[{'triangle':t['id'],'polygon':t['polygon'],'v':t['v'],'lower_vertices':sorted(set(t['v'])&set(verts['lower'])),'upper_vertices':sorted(set(t['v'])&set(verts['upper'])),'other_vertices':sorted(set(t['v'])-set(verts['lower'])-set(verts['upper']))} for t in groups['vertical']],'nonmanifold_edges':[{'v':list(e),'triangles':ids} for e,ids in edgefaces.items() if len(ids)!=2],'crosscheck_lower_exact':newmap==oldmap,'crosscheck_perimeter_exact':newedges==oldedges}
# Full piecewise-linear vertical thickness; all overlap-cell vertices attain extrema.
thick=[]
for lo in groups['lower']:
 for up in groups['upper']:
  q=clip(lo['xy'],up['xy']);ar=area(q)
  if ar>1e-10:
   values=[height(up,x)-height(lo,x) for x in q];thick.append({'lower':lo['id'],'upper':up['id'],'xy':q,'area':ar,'thickness_at_vertices':values})
# Actual complete top/brace footprint overlay, with explicit contact-clipped polygons.
brace=[t for t in actual[names[2]]['evaluated']['triangles'] if t['role']=='lower'];contacts=[];overlays=[]
def clip_gap(poly,fun,limit,sign):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  va=sign*fun(a)-limit;vb=sign*fun(b)-limit;ina=va<=1e-10;inb=vb<=1e-10
  if ina!=inb:
   f=va/(va-vb);out.append([a[i]+f*(b[i]-a[i]) for i in range(2)])
  if inb:out.append(b)
 return out
for up in groups['upper']:
 for br in brace:
  q=clip(up['xy'],br['xy']);ar=area(q)
  if ar<=1e-10:continue
  gap=lambda xy:height(br,xy)-height(up,xy)
  overlays.append({'shoe_triangle':up['id'],'brace_triangle':br['id'],'brace_polygon':br['polygon'],'xy':q,'area':ar,'gap_at_vertices':[gap(x) for x in q]})
  c=clip_gap(q,gap,.02,1)
  if c:c=clip_gap(c,gap,.02,-1)
  if area(c)>1e-10:contacts.append({'shoe_triangle':up['id'],'shoe_polygon':up['polygon'],'brace_triangle':br['id'],'brace_polygon':br['polygon'],'xy':c,'area':area(c),'shoe_xyz':[[*x,height(up,x)] for x in c],'brace_xyz':[[*x,height(br,x)] for x in c],'gap_at_vertices':[gap(x) for x in c]})
toparea=sum(area(t['xy']) for t in groups['upper']);contactunion=union_analysis([x['xy'] for x in contacts]) if contacts else {'union_area':0,'overlaps':[]};thickarea=sum(x['area'] for x in thick)
interfaces={'vertical_thickness_definition':'world Z distance between actual upper/lower piecewise-linear surfaces over full XY triangle-pair intersections, not minimum Euclidean wall thickness','thickness_cells':thick,'minimum_vertical_thickness':min(v for x in thick for v in x['thickness_at_vertices']),'maximum_vertical_thickness':max(v for x in thick for v in x['thickness_at_vertices']),'thickness_area':thickarea,'top_projected_area':toparea,'brace_top_overlays':overlays,'brace_contact_cells':contacts,'brace_contact_projected_union_area':contactunion['union_area'],'brace_contact_overlap_pairs':contactunion['overlaps'],'brace_contact_shoe_triangle_ids':sorted(set(x['shoe_triangle'] for x in contacts)),'brace_contact_shoe_polygon_ids':sorted(set(x['shoe_polygon'] for x in contacts)),'brace_contact_brace_triangle_ids':sorted(set(x['brace_triangle'] for x in contacts)),'brace_contact_gap_extrema':[min(v for x in contacts for v in x['gap_at_vertices']),max(v for x in contacts for v in x['gap_at_vertices'])] if contacts else None}
after=scene_snapshot();assert before==after and sha(p)==source['sha256'];assert all(sha(ROOT/x['path'])==x['sha256'] for x in refs)
checks={'all1943objects_scene_exact':before==after,'source_bytes_exact':sha(p)==source['sha256'],'lower164_exact':len(groups['lower'])==164 and classification['crosscheck_lower_exact'],'perimeter34_exact':len(lowper)==34 and classification['crosscheck_perimeter_exact'],'raw_eval_vertices_exact':actual[names[0]]['raw']['vertices']==shoe['vertices'],'raw_eval_polygons_exact':actual[names[0]]['raw']['polygons']==shoe['polygons'],'closed_triangle_topology':not classification['nonmanifold_edges'],'top_bottom_vertex_sets_disjoint':not classification['top_bottom_shared_vertex_ids'],'thickness_covers_top':abs(thickarea-toparea)<=1e-6,'positive_vertical_thickness':interfaces['minimum_vertical_thickness']>0}
for name,data in [('actual_geometry',actual),('interface_map',classification),('interface_metrics',interfaces),('scene_snapshot_before',before),('scene_snapshot_after',after)]: (R/'data'/f'{name}.json').write_text(json.dumps(data,indent=2))
summary={'checks':checks,'all_passed':all(checks.values()),'counts':{k:len(v) for k,v in groups.items()},'vertices':len(shoe['vertices']),'polygons':len(shoe['polygons']),'triangles':len(tris),'thickness_range':[interfaces['minimum_vertical_thickness'],interfaces['maximum_vertical_thickness']],'top_projected_area':toparea,'contact_union_area':contactunion['union_area'],'contact_gap_extrema':interfaces['brace_contact_gap_extrema'],'contact_shoe_faces':len(interfaces['brace_contact_shoe_triangle_ids']),'contact_brace_faces':len(interfaces['brace_contact_brace_triangle_ids']),'contact_overlap_pairs':len(contactunion['overlaps']),'input_sha256':source['sha256'],'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'seconds':time.monotonic()-start,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_changes':0}
(R/'data/summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary));assert all(checks.values()),checks
