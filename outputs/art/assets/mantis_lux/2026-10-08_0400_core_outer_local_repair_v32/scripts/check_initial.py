"""Independent actual saved-candidate inspection. No model construction/edit/save."""
import sys,time,resource,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from read_utils import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;T=time.monotonic();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();I=json.loads((R/'data/inputs.json').read_text());P=json.loads((R/'data/parameters.json').read_text());prov=json.loads((ROOT/I[18]['path']).read_text());candidate=R/'workfiles/outer_local_initial.blend';ch=sha(candidate);source=ROOT/I[0]['path'];targets=['B14.core.base.05','B16.core.contact.outer.1'];checks=[]
def check(n,b,d):checks.append({'name':n,'passed':bool(b),'detail':d})
def props(o):return {'name':o.name,'parent':o.parent.name if o.parent else None,'world':[list(v) for v in o.matrix_world],'basis':[list(v) for v in o.matrix_basis],'materials':[m.name if m else None for m in o.data.materials],'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'props':{k:str(v) for k,v in o.items()},'collections':sorted(c.name for c in o.users_collection),'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers]}
def rawprops(o):return [{'material':p.material_index,'smooth':p.use_smooth} for p in o.data.polygons]
def bbox(g):return [[min(p[i] for p in g['vertices']) for i in range(3)],[max(p[i] for p in g['vertices']) for i in range(3)]]
def overlap(a,b):return all(a[0][k]<=b[1][k]+.0001 and b[0][k]<=a[1][k]+.0001 for k in range(3))
def layers(o):
 m=o.data;out={'mesh_properties':{k:str(v) for k,v in m.items()},'has_custom_normals':m.has_custom_normals,'uv_names':[x.name for x in m.uv_layers],'attributes':{},'polygon_loops':[list(p.loop_indices) for p in m.polygons],'edges':[list(e.vertices) for e in m.edges]}
 for a in m.attributes:
  if a.name in {'position','.edge_verts','.corner_vert','.corner_edge'}:continue
  vals=[]
  for x in a.data:
   prop=next((k for k in ['value','vector','color','uv'] if hasattr(x,k)),None)
   if prop is None:vals.append({'unsupported_attribute_rna':str(type(x))});continue
   v=getattr(x,prop)
   try:v=list(v)
   except TypeError:pass
   vals.append(v)
  out['attributes'][a.name]={'domain':a.domain,'type':a.data_type,'values':vals}
 return out
bpy.ops.wm.open_mainfile(filepath=str(source));oldscene=scene_snapshot();old={n:geometry(bpy.data.objects[n]) for n in targets};oldprops={n:props(bpy.data.objects[n]) for n in targets};oldface={n:rawprops(bpy.data.objects[n]) for n in targets};oldlayers={n:layers(bpy.data.objects[n]) for n in targets};oldtrees={n:tree(g) for n,g in old.items()};oldbase=tri_records(old[targets[0]]);oldbox={n:bbox(g) for n,g in old.items()};neighbors={}
for o in bpy.data.objects:
 if o.type!='MESH' or o.name in targets:continue
 worldbounds=[o.matrix_world@Vector(p) for p in o.bound_box];box=[[min(p[k] for p in worldbounds) for k in range(3)],[max(p[k] for p in worldbounds) for k in range(3)]]
 if any(overlap(box,b) for b in oldbox.values()):neighbors[o.name]=geometry(o)
bpy.ops.wm.open_mainfile(filepath=str(candidate));now=scene_snapshot();actual={n:geometry(bpy.data.objects[n]) for n in targets};base=actual[targets[0]];shoe=actual[targets[1]];bt=tri_records(base);st=tri_records(shoe);bupper=[t for t in bt if t['role']=='upper'];blow=[t for t in bt if t['role']=='lower'];upper=[t for t in st if t['role']=='upper'];lower=[t for t in st if t['role']=='lower']
changed=[n for n,h in oldscene['objects'].items() if n not in targets and now['objects'].get(n)!=h];check('1941_non_target_exact',not changed and set(now['objects'])==set(oldscene['objects']),{'changed':changed,'count':len(oldscene['objects'])-2});check('target_nonmesh_exact',all(props(bpy.data.objects[n])==oldprops[n] for n in targets),{n:props(bpy.data.objects[n]) for n in targets});check('presentation_and_counts',now['materials']==oldscene['materials'] and now['worlds']==oldscene['worlds'] and now['datablock_counts']==oldscene['datablock_counts'],now['datablock_counts'])
mp={int(k):v for k,v in P['base']['original_to_new_vertex'].items()};protected=P['base']['protected_original_polygon_ids'];bad=[]
for newpoly,oldpoly in enumerate(protected):
 original=[old[targets[0]]['vertices'][j] for j in old[targets[0]]['polygons'][oldpoly]];got=[base['vertices'][j] for j in base['polygons'][newpoly]]
 if original!=got or oldface[targets[0]][oldpoly]!=rawprops(bpy.data.objects[targets[0]])[newpoly]:bad.append([oldpoly,newpoly])
check('base_all344_protected_faces_exact',not bad and len(protected)==len(old[targets[0]]['polygons'])-72,{'protected_polygons':len(protected),'bad':bad})
# Exact custom/UV/domain layers on every protected element; no unsupported schema can silently pass.
newlayers={n:layers(bpy.data.objects[n]) for n in targets};layer_differences=[]
for name in targets:
 before=oldlayers[name];after=newlayers[name]
 for key in ['mesh_properties','has_custom_normals','uv_names']:
  if before[key]!=after[key]:layer_differences.append([name,key])
 if set(before['attributes'])!=set(after['attributes']):layer_differences.append([name,'attribute_names'])
 poly_pairs=list(enumerate(range(len(shoe['polygons'])))) if name==targets[1] else list(enumerate(protected))
 # pairs are newpolygon, oldpolygon
 vertex_pairs=[(i,i) for i in range(200)] if name==targets[1] else [(mp[i],i) for i in sorted(set(j for k in protected for j in old[name]['polygons'][k]))]
 newedge={tuple(sorted(e)):i for i,e in enumerate(after['edges'])};protected_edges=set(tuple(sorted((u,v))) for ni,oi in poly_pairs for u,v in zip(old[name]['polygons'][oi],old[name]['polygons'][oi][1:]+old[name]['polygons'][oi][:1]));edge_pairs=[]
 for oi,e in enumerate(before['edges']):
  if tuple(sorted(e)) not in protected_edges:continue
  mapped=tuple(sorted(e if name==targets[1] else [mp[j] for j in e]));ni=newedge.get(mapped)
  if ni is None:layer_differences.append([name,'missing_protected_edge',e])
  else:edge_pairs.append((ni,oi))
 corner_pairs=[(n,o) for ni,oi in poly_pairs for n,o in zip(after['polygon_loops'][ni],before['polygon_loops'][oi])]
 for key,a0 in before['attributes'].items():
  a1=after['attributes'].get(key)
  if not a1 or a1['domain']!=a0['domain'] or a1['type']!=a0['type']:layer_differences.append([name,key,'schema']);continue
  pairs={'POINT':vertex_pairs,'FACE':poly_pairs,'CORNER':corner_pairs,'EDGE':edge_pairs}.get(a0['domain'])
  if pairs is None:layer_differences.append([name,key,'unsupported_domain']);continue
  if any(a0['values'][oi]!=a1['values'][ni] or isinstance(a0['values'][oi],dict) for ni,oi in pairs):layer_differences.append([name,key,'protected_values_changed'])
check('target_custom_UV_protected_layer_properties',not layer_differences,{'differences':layer_differences,'source_layers':{n:list(v['attributes']) for n,v in oldlayers.items()},'note':'Topology-index attributes position/edge_verts/corner_vert/corner_edge are independently mapped by geometry checks; all other existing domains compared on protected elements'})
(R/'data/target_layer_records.json').write_text(json.dumps({'source':oldlayers,'candidate':newlayers,'differences':layer_differences},indent=2))
# SourceIDs/geometry preserved independently of mesh-array reindexing.
old_to_new_polygon={oldpoly:i for i,oldpoly in enumerate(protected)};source_ids=sorted(set(x['source_triangle'] for x in prov['lower_polygons']));source_mismatch=[]
for oldid in source_ids:
 t=oldbase[oldid];ni=old_to_new_polygon[t['polygon']];p=[base['vertices'][j] for j in base['polygons'][ni]]
 if p!=t['xyz']:source_mismatch.append(oldid)
check('all61_carrier_whole_source_faces_exact',len(source_ids)==61 and not source_mismatch,{'source_ids':source_ids,'mismatch':source_mismatch})
check('shoe_whole_top_and_allXY_exact',len(shoe['vertices'])==200 and all(shoe['vertices'][i][:2]==old[targets[1]]['vertices'][i][:2] for i in range(200)) and all(shoe['vertices'][i]==old[targets[1]]['vertices'][i] for i in range(100,200)) and shoe['polygons']==old[targets[1]]['polygons'] and rawprops(bpy.data.objects[targets[1]])==oldface[targets[1]],'Entire100top vertices/164top faces/34upper edges, all200XY, polygon layout/properties exact; brace is one of1941 exact objects')
check('base_boundary_coordinates_exact',all(base['vertices'][mp[j]]==old[targets[0]]['vertices'][j] for e in P['base']['original_boundary_edges'] for j in e),'All34original boundary vertices exact; no additions or protected-face splits')
# Actual topology, signed volume, and entire top/bottom height coverage.
topologies={};thickness={}
for n,g in actual.items():
 ts=tri_records(g);edges=collections.defaultdict(list);adj={i:set() for i in range(len(g['vertices']))};seen=set();dup=0
 for t in ts:
  key=tuple(sorted(tuple(p) for p in t['xyz']));dup+=key in seen;seen.add(key)
  for u,v in zip(t['v'],t['v'][1:]+t['v'][:1]):edges[tuple(sorted((u,v)))].append((u,v));adj[u].add(v);adj[v].add(u)
 unvisited=set(adj);components=[]
 while unvisited:
  todo=[next(iter(unvisited))];comp=set()
  while todo:
   i=todo.pop()
   if i in comp:continue
   comp.add(i);todo.extend(adj[i]-comp)
  unvisited-=comp;components.append(len(comp))
 ref=Vector(g['vertices'][0]);volume=sum((Vector(t['xyz'][0])-ref).dot((Vector(t['xyz'][1])-ref).cross(Vector(t['xyz'][2])-ref))/6 for t in ts)
 topo={'vertices':len(g['vertices']),'triangles':len(ts),'nonmanifold':sum(len(x)!=2 for x in edges.values()),'wrong_orientation':sum(len(x)==2 and x[0]!=tuple(reversed(x[1])) for x in edges.values()),'degenerate':sum(t['area3d']<1e-8 for t in ts),'duplicates':dup,'components':components,'volume':volume};topologies[n]=topo;check(n+'_closed_positive',not any(topo[k] for k in ['nonmanifold','wrong_orientation','degenerate','duplicates']) and len(components)==1 and volume>0,topo)
 up=[t for t in ts if t['role']=='upper'];low=[t for t in ts if t['role']=='lower'];cells=[]
 for a in low:
  for b in up:
   q=clip(a['xy'],b['xy']);ar=area(q)
   if ar>1e-10:cells.append({'lower':a['id'],'upper':b['id'],'xy':q,'area':ar,'values':[height(b,p)-height(a,p) for p in q]})
 vals=[v for c in cells for v in c['values']];ua=union_analysis([t['xy'] for t in up]);la=union_analysis([t['xy'] for t in low]);total=sum(c['area'] for c in cells);thickness[n]={'range':[min(vals),max(vals)],'top_area':ua['union_area'],'bottom_area':la['union_area'],'covered_area':total,'upper_overlaps':ua['overlaps'],'lower_overlaps':la['overlaps'],'cells':cells}
 check(n+'_whole_vertical_thickness',min(vals)>0 and not ua['overlaps'] and not la['overlaps'] and abs(total-ua['union_area'])<1e-5 and abs(total-la['union_area'])<1e-5,{k:v for k,v in thickness[n].items() if k!='cells'})
# Entire lower-foot triangles, with highest actual upper surface guaranteed by disjoint complete base upper projection.
contact=[]
for a in lower:
 for b in bupper:
  q=clip(a['xy'],b['xy']);ar=area(q)
  if ar>1e-10:contact.append({'foot_triangle':a['id'],'base_triangle':b['id'],'source_role':b['role'],'xy':q,'area':ar,'gap_vertices':[height(a,p)-height(b,p) for p in q]})
gaps=[v for c in contact for v in c['gap_vertices']];coverage=sum(c['area'] for c in contact);footarea=sum(area(t['xy']) for t in lower);check('full_foot_bearing_nonpenetration',bool(gaps) and min(gaps)>=-.0001 and max(abs(v) for v in gaps)<=.02 and abs(coverage-footarea)<1e-6 and not thickness[targets[0]]['upper_overlaps'],{'gap_range':[min(gaps),max(gaps)],'area':footarea,'covered_area':coverage,'cells':len(contact),'nonpenetration_precision':.0001,'note':'Linear extrema on all triangle intersections, complete interiors and boundaries; base upper union no duplicate heights'})
# Complete top-to-brace relationship by full actual coordinates and clipped overlay equality.
brace=geometry(bpy.data.objects['B14.core.brace.0']);brlow=[t for t in tri_records(brace) if t['role']=='lower'];topoverlay=[]
for a in upper:
 for b in brlow:
  q=clip(a['xy'],b['xy']);ar=area(q)
  if ar>1e-10:topoverlay.append({'shoe_triangle':a['id'],'brace_triangle':b['id'],'brace_polygon':b['polygon'],'xy':q,'area':ar,'gap_at_vertices':[height(b,p)-height(a,p) for p in q]})
oldinterfaces=json.loads((ROOT/I[8]['path']).parent.joinpath('interface_metrics.json').read_text());check('whole_upper_brace_contact_and_free_domain_exact',topoverlay==oldinterfaces['brace_top_overlays'],{'overlay_cells':len(topoverlay),'contact_area_original':oldinterfaces['brace_contact_projected_union_area'],'all_gap_range':[min(v for c in topoverlay for v in c['gap_at_vertices']),max(v for c in topoverlay for v in c['gap_at_vertices'])]})
# Normal variation from actual geometry, separating knee and keeping source-face mapping.
outerpoly=set(P['base']['outer_new_polygon_indices']);internal={};btbyid={t['id']:t for t in bt}
for label,ids in [('outer',{t['id'] for t in bt if t['polygon'] in outerpoly}),('inner',{t['id'] for t in bt if t['role']=='upper' and t['polygon'] not in outerpoly})]:
 edges=collections.defaultdict(list)
 for t in bt:
  if t['id'] not in ids:continue
  for u,v in zip(t['v'],t['v'][1:]+t['v'][:1]):edges[tuple(sorted((u,v)))].append(t['id'])
 turns=[math.degrees(math.acos(max(-1,min(1,Vector(btbyid[v[0]]['normal']).dot(Vector(btbyid[v[1]]['normal'])))))) for v in edges.values() if len(v)==2];internal[label]={'triangles':len(ids),'internal_edges':len(turns),'max_angle':max(turns),'over20':sum(x>20 for x in turns)}
check('actual_outer_normal_goal',internal['outer']['max_angle']<=15 and internal['outer']['over20']==0,internal)
# Repeat exact established carrier lower/top sampling with old source IDs and new actual base ray source.
carrier=geometry(bpy.data.objects['B16.core.contact.carrier.05']);back=geometry(bpy.data.objects['B16.core.band_backing.05']);ct=tri_records(carrier);basetree=tree(base);backtree=tree(back);pmap={x['polygon']:x for x in prov['lower_polygons']};bottomsamples=[];topsamples=[]
def lattice(xyz):return [[sum(w[k]*xyz[k][d] for k in range(3))/6 for d in range(3)] for a in range(7) for b in range(7-a) for w in [[a,b,6-a-b]]]
def edgedistance(t,p):return min(cross(a,b,p)/math.dist(a,b) for a,b in zip(t['xy'],t['xy'][1:]+t['xy'][:1]) if math.dist(a,b)>1e-12)
for t in ct:
 if t['role']=='lower':
  source_t=oldbase[pmap[t['polygon']]['source_triangle']]
  for p in lattice(t['xyz']):
   z=height(source_t,p);gap=p[2]-z;rows=[]
   for direction in [-1,1]:
    q,n,ix,dist=basetree.ray_cast(Vector((p[0],p[1],p[2]-direction*.1)),Vector((0,0,direction)),.2);hit=bt[ix] if q is not None else None;hz=height(hit,p) if hit else None;rows.append({'hit_triangle':ix if hit else None,'gap':p[2]-q.z if hit else None,'source_delta':hz-z if hit else None,'ray_plane_delta':q.z-hz if hit else None,'passed':hit is not None and n.z>0 and abs(p[2]-q.z)<=.02 and abs(hz-z)<=.0001 and abs(q.z-hz)<=.0001 and edgedistance(hit,p)>=-.0001})
   bottomsamples.append({'point':p,'source_original_id':source_t['id'],'analytic_gap':gap,'queries':rows,'passed':abs(gap-.005)<=.0001 and edgedistance(source_t,p)>=-.0001 and all(x['passed'] for x in rows)})
 elif t['role']=='upper':
  for p in lattice(t['xyz']):
   q,n,ix,dist=backtree.ray_cast(Vector(p),Vector((0,0,1)),.1);gap=q.z-p[2] if q is not None else None;topsamples.append({'point':p,'gap':gap,'hit':ix if q is not None else None,'passed':gap is not None and abs(gap)<=.02 and n.z<0 and abs(p[2]-239)<=.0001})
check('carrier3640_lower_and3640_top_regression',len(bottomsamples)==len(topsamples)==3640 and all(x['passed'] for x in bottomsamples+topsamples),{'lower_count':len(bottomsamples),'top_count':len(topsamples),'lower_fail':sum(not x['passed'] for x in bottomsamples),'top_fail':sum(not x['passed'] for x in topsamples)})
# Paircheck export includes relevant old/new neighbor candidates, adding any actual newly-overlapping neighbors.
newbox={n:bbox(g) for n,g in actual.items()}
for o in bpy.data.objects:
 if o.type!='MESH' or o.name in targets or o.name in neighbors:continue
 worldbounds=[o.matrix_world@Vector(p) for p in o.bound_box];box=[[min(p[k] for p in worldbounds) for k in range(3)],[max(p[k] for p in worldbounds) for k in range(3)]]
 if any(overlap(box,b) for b in newbox.values()):neighbors[o.name]=geometry(o)
count=sum(len(geometry(o)['triangles']) for o in bpy.data.objects if o.type=='MESH');check('scene_budget',len(bpy.data.objects)==1943 and count<=400000,{'objects':len(bpy.data.objects),'triangles':count});check('candidate_and_input_bytes_unchanged',sha(candidate)==ch and all(sha(ROOT/x['path'])==x['sha256'] for x in I),ch)
result={'candidate_sha256':ch,'passed':all(x['passed'] for x in checks),'checks':checks,'actual_targets':actual,'old_targets':old,'nearby_unchanged_geometry':neighbors,'topology':topologies,'normal_variation':internal,'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'self_neighbor_intersection_status':'pending separate enumerated actual-triangle pair script; no BVH-self-overlap pass inferred','visual_status':'pending actual original-light views'}
for n,data in [('check_initial',result),('actual_thickness',thickness),('actual_foot_contact',contact),('actual_top_brace_overlay',topoverlay),('carrier_lower_samples',bottomsamples),('carrier_top_samples',topsamples)]: (R/'data'/f'{n}.json').write_text(json.dumps(data,indent=2))
print(json.dumps({'passed':result['passed'],'checks':[(x['name'],x['passed']) for x in checks],'nearby_objects':len(neighbors),'seconds':result['seconds']}));sys.exit(0 if result['passed'] else 1)
