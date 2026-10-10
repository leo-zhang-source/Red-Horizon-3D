"""Independent reopened actual mesh check; no construction, geometry edits or save."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from numeric_utils import *
from mathutils.geometry import intersect_ray_tri
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text());P=json.loads((RUN/'data/parameters.json').read_text());prov=json.loads((RUN/'data/provenance_t0.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ref in I.values():assert sha(ROOT/ref['path'])==ref['sha256']
source=ROOT/I['candidate']['path'];candidate=RUN/'workfiles/carrier05_t0.blend';candidate_sha=sha(candidate)
def properties(o):
 return {'name':o.name,'parent':o.parent.name if o.parent else None,'world':[list(r) for r in o.matrix_world],'basis':[list(r) for r in o.matrix_basis],'materials':[m.name if m else None for m in o.data.materials],'used_material_indices':sorted(set(p.material_index for p in o.data.polygons)),'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'props':{k:str(v) for k,v in o.items()},'collections':sorted(c.name for c in o.users_collection),'modifiers':[(m.name,m.type) for m in o.modifiers]}
bpy.ops.wm.open_mainfile(filepath=str(source));original=scene_snapshot();targetprops=properties(bpy.data.objects[P['target']]);sourcebase=geometry(bpy.data.objects[P['support']]);src=tri_records(sourcebase);source_tree=tree(sourcebase)
bpy.ops.wm.open_mainfile(filepath=str(candidate));now=scene_snapshot();g=geometry(bpy.data.objects[P['target']]);actual=tri_records(g);back=geometry(bpy.data.objects[P['backing']]);backtree=tree(back);checks=[]
def check(name,ok,detail):checks.append({'name':name,'passed':bool(ok),'detail':detail})
check('1942_non_target_exact',set(now['objects'])==set(original['objects']) and all(now['objects'].get(n)==h for n,h in original['objects'].items() if n!=P['target']),{'count':len(original['objects'])-1,'changed':[n for n,h in original['objects'].items() if n!=P['target'] and now['objects'].get(n)!=h]})
check('target_non_geometry_properties',properties(bpy.data.objects[P['target']])==targetprops,{'original':targetprops,'actual':properties(bpy.data.objects[P['target']])})
check('materials_worlds_exact',original['materials']==now['materials'] and original['worlds']==now['worlds'],'All original material and world records')
check('source_provenance_fingerprint',digest(sourcebase)==prov['source_geometry_sha256'],digest(sourcebase))
lower=[t for t in actual if t['role']=='lower'];top=[t for t in actual if t['role']=='upper'];walls=[t for t in actual if t['role']=='vertical'];pmap={x['polygon']:x for x in prov['lower_polygons']}
check('actual_surface_roles',bool(lower) and bool(top) and len(lower)+len(top)+len(walls)==len(actual) and all(t['polygon'] in pmap and max(v[2] for v in t['xyz'])<239-.0001 for t in lower) and all(all(abs(v[2]-239)<=.0001 for v in t['xyz']) for t in top),{'lower_triangles':len(lower),'top_triangles':len(top),'wall_triangles':len(walls),'unexpected_lower_polygons':[t['polygon'] for t in lower if t['polygon'] not in pmap]})
def signed_edge_distance(t,p):
 poly=t['xy'];return min(cross(a,b,p)/math.dist(a,b) for a,b in zip(poly,poly[1:]+poly[:1]) if math.dist(a,b)>1e-12)
def barycentric(t,p):
 a,b,c=t['xyz'];den=cross(a,b,c);u=cross(p,b,c)/den;v=cross(a,p,c)/den;return [u,v,1-u-v]
def lattice(xyz):
 return [[sum(weights[k]*xyz[k][d] for k in range(3))/6 for d in range(3)] for a in range(7) for b in range(7-a) for weights in [[a,b,6-a-b]]]
bottom=[];top_samples=[];thickness=[]
for t in lower:
 owner=pmap.get(t['polygon']);st=src[owner['source_triangle']] if owner else None
 for p in lattice(t['xyz']):
  z=height(st,p) if st else None;row={'actual_triangle':t['id'],'polygon':t['polygon'],'point':p,'declared_source_triangle':st['id'] if st else None,'declared_source_polygon':st['polygon'] if st else None,'barycentric':barycentric(st,p) if st else None,'source_edge_signed_distance':signed_edge_distance(st,p) if st else None,'analytic_signed_gap':p[2]-z if z is not None else None,'queries':{}}
  for mode,direction in [('down',-1),('up',1)]:
   origin=[p[0],p[1],p[2]+.1 if direction==-1 else p[2]-.1];q,n,index,d=source_tree.ray_cast(Vector(origin),Vector((0,0,direction)),.2)
   hit=src[index] if q is not None else None;hitplane=height(hit,p) if hit else None
   row['queries'][mode]={'origin':origin,'direction':direction,'length':.2,'hit_triangle':index if hit else None,'hit_polygon':hit['polygon'] if hit else None,'hit_xyz':list(q) if hit else None,'hit_normal':list(n) if hit else None,'signed_gap':p[2]-q.z if hit else None,'hit_plane_minus_declared':hitplane-z if hitplane is not None and z is not None else None,'ray_minus_hit_plane':q.z-hitplane if hitplane is not None else None,'hit_source_edge_signed_distance':signed_edge_distance(hit,p) if hit else None}
  row['passed']=st is not None and row['source_edge_signed_distance']>=-.0001 and abs(row['analytic_signed_gap']-.005)<=.0001 and abs(row['analytic_signed_gap'])<=.02 and all(q['hit_triangle'] is not None and q['hit_normal'][2]>0 and abs(q['signed_gap'])<=.02 and abs(q['signed_gap']-row['analytic_signed_gap'])<=.0001 and abs(q['hit_plane_minus_declared'])<=.0001 and abs(q['ray_minus_hit_plane'])<=.0001 and q['hit_source_edge_signed_distance']>=-.0001 for q in row['queries'].values())
  bottom.append(row);thickness.append(239-p[2])
for t in top:
 for p in lattice(t['xyz']):
  q,n,index,d=backtree.ray_cast(Vector((p[0],p[1],p[2])),Vector((0,0,1)),.1);gap=q.z-p[2] if q is not None else None
  top_samples.append({'actual_triangle':t['id'],'point':p,'hit_triangle':index if q is not None else None,'hit_xyz':list(q) if q is not None else None,'hit_normal':list(n) if q is not None else None,'gap':gap,'passed':gap is not None and abs(gap)<=.02 and n.z<0 and abs(p[2]-239)<=.0001})
check('all_actual_lower_faces_three_way',bool(bottom) and all(x['passed'] for x in bottom),{'samples':len(bottom),'failed':sum(not x['passed'] for x in bottom),'missing_rays':sum(q['hit_triangle'] is None for x in bottom for q in x['queries'].values()),'min_gap':min(x['analytic_signed_gap'] for x in bottom if x['analytic_signed_gap'] is not None),'max_gap':max(x['analytic_signed_gap'] for x in bottom if x['analytic_signed_gap'] is not None)})
check('top_backing_full_samples',bool(top_samples) and all(x['passed'] for x in top_samples),{'samples':len(top_samples),'failed':sum(not x['passed'] for x in top_samples),'missing':sum(x['hit_triangle'] is None for x in top_samples),'minimum_thickness':min(thickness) if thickness else None,'maximum_thickness':max(thickness) if thickness else None})
check('positive_thickness',bool(thickness) and min(thickness)>0,{'minimum':min(thickness),'maximum':max(thickness)})
# Actual complete topology, independent of author roles.
edges={};adj={i:set() for i in range(len(g['vertices']))};duplicates=set();duplicate_count=0
for t in actual:
 key=tuple(sorted(tuple(v) for v in t['xyz']))
 if key in duplicates:duplicate_count+=1
 duplicates.add(key)
 for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b));adj[a].add(b);adj[b].add(a)
unvisited=set(adj);components=[]
while unvisited:
 seen=set();todo=[next(iter(unvisited))]
 while todo:
  v=todo.pop()
  if v in seen:continue
  seen.add(v);todo.extend(adj[v]-seen)
 unvisited-=seen;components.append(len(seen))
reference=Vector(g['vertices'][0]);volume=sum((Vector(t['xyz'][0])-reference).dot((Vector(t['xyz'][1])-reference).cross(Vector(t['xyz'][2])-reference))/6 for t in actual)
topology={'nonmanifold_edges':sum(len(x)!=2 for x in edges.values()),'inconsistent_edge_orientation':sum(len(x)==2 and x[0]!=tuple(reversed(x[1])) for x in edges.values()),'degenerate_triangles':sum(t['area3d']<1e-8 for t in actual),'duplicate_triangles':duplicate_count,'connected_components':components,'signed_volume':volume,'vertices':len(g['vertices']),'triangles':len(actual)}
check('one_closed_orientable_positive_solid',not any(topology[x] for x in ['nonmanifold_edges','inconsistent_edge_orientation','degenerate_triangles','duplicate_triangles']) and len(components)==1 and volume>0,topology)
# Pair candidates from BVH, followed by real coplanar area or segment/triangle intersection.
tb=tree(g);pairs=sorted(set(tuple(sorted(pair)) for pair in tb.overlap(tb) if pair[0]!=pair[1]));selfhits=[]
for ia,ib in pairs:
 a=actual[ia];b=actual[ib];pa=[Vector(p) for p in a['xyz']];pb=[Vector(p) for p in b['xyz']];na=(pa[1]-pa[0]).cross(pa[2]-pa[0]);nb=(pb[1]-pb[0]).cross(pb[2]-pb[0]);shared=set(a['v'])&set(b['v'])
 if na.length<1e-12 or nb.length<1e-12:continue
 coplanar=na.normalized().cross(nb.normalized()).length<1e-6 and max(abs((p-pa[0]).dot(na.normalized())) for p in pb)<1e-5
 if coplanar:
  drop=max(range(3),key=lambda k:abs(na[k]));dims=[k for k in range(3) if k!=drop];qa=ccw([[p[k] for k in dims] for p in pa]);qb=ccw([[p[k] for k in dims] for p in pb]);overlap=area(clip(qa,qb))
  if overlap>1e-8:selfhits.append({'triangles':[ia,ib],'kind':'coplanar_area','area':overlap})
 else:
  for edgepts,facepts in [(pa,pb),(pb,pa)]:
   for x,y in zip(edgepts,edgepts[1:]+edgepts[:1]):
    delta=y-x
    if delta.length<1e-9:continue
    q=intersect_ray_tri(facepts[0],facepts[1],facepts[2],delta,x,True)
    if q is None:continue
    u=(q-x).dot(delta)/delta.length_squared
    if u< -1e-6 or u>1+1e-6:continue
    if any((q-Vector(g['vertices'][j])).length<1e-4 for j in shared):continue
    if len(shared)>=2:
     sv=[Vector(g['vertices'][j]) for j in shared];d=sv[1]-sv[0];v=(q-sv[0]).dot(d)/d.length_squared
     if -.000001<=v<=1.000001 and (q-(sv[0]+v*d)).length<1e-4:continue
    selfhits.append({'triangles':[ia,ib],'kind':'segment_intersection','point':list(q)})
check('no_actual_self_intersections',not selfhits,{'bvh_candidate_pairs':len(pairs),'unexpected_intersections':selfhits})
# Actual lower projection union, source-edge correspondence and nominal boundary capsules.
lower_polys=[t['xy'] for t in lower];union=union_analysis(lower_polys);domain=prov['domain'];domainarea=area(domain);cell_coverage=[]
for k,c in enumerate(prov['cells']):
 clipped=[clip(p,c) for p in lower_polys];u=union_analysis([p for p in clipped if area(p)>1e-12],c);cell_coverage.append({'cell':k,'domain_area':area(c),'union_area':u['union_area'],'hole_intervals':u['hole_intervals']})
loweredges={}
for t in lower:
 for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):loweredges.setdefault(tuple(sorted((a,b))),[]).append(t)
nomedges=list(zip(domain,domain[1:]+domain[:1]));boundary=[];intervals={j:[] for j in range(len(nomedges))};shared_source=[]
def distseg(p,a,b):
 d=[b[k]-a[k] for k in range(2)];dd=sum(x*x for x in d);u=sum((p[k]-a[k])*d[k] for k in range(2))/dd;v=max(0,min(1,u));return math.hypot(*[p[k]-a[k]-v*d[k] for k in range(2)]),u
for e,uses in loweredges.items():
 points=[g['vertices'][j] for j in e]
 if len(uses)==1:
  matches=[]
  for k,(a,b) in enumerate(nomedges):
   ds=[distseg(p,a,b) for p in points]
   if max(d[0] for d in ds)<=.0001:matches.append(k);intervals[k].append(sorted(d[1] for d in ds))
  boundary.append({'edge':list(e),'xyz':points,'matching_nominal_edges':matches})
 elif len(uses)==2:
  owners=[src[pmap[t['polygon']]['source_triangle']] for t in uses if t['polygon'] in pmap]
  pts=points+[[sum(p[k] for p in points)/2 for k in range(3)]]
  shared_source.append({'edge':list(e),'owners':[t['id'] for t in owners],'differences':[height(owners[0],p)-height(owners[1],p) for p in pts] if len(owners)==2 else None})
nominal_coverage=[]
for k,spans in intervals.items():
 cursor=0.;gaps=[];length=math.dist(*nomedges[k])
 for a,b in sorted(spans):
  if (a-cursor)*length>.0001:gaps.append([cursor,a])
  cursor=max(cursor,b)
 if (1-cursor)*length>.0001:gaps.append([cursor,1])
 nominal_coverage.append({'edge':k,'covered_intervals':spans,'gaps':gaps})
coverage_detail={'union_area':union['union_area'],'nominal_area':domainarea,'relative_area_error':abs(union['union_area']-domainarea)/domainarea,'positive_area_overlaps':union['overlaps'],'cells':cell_coverage,'boundary':boundary,'nominal_coverage':nominal_coverage,'boundary_method':'Every actual boundary segment endpoint lies within one nominal segment capsule0.0001m; convexity bounds entire segment. Nominal edges covered by projected intervals at same tolerance. Not a sampled Hausdorff claim.','shared_source_edges':shared_source}
check('full_projection_and_nominal_boundary',not union['overlaps'] and coverage_detail['relative_area_error']<=1e-6 and all(not c['hole_intervals'] and abs(c['union_area']-c['domain_area'])/c['domain_area']<=1e-6 for c in cell_coverage) and all(x['matching_nominal_edges'] for x in boundary) and all(not x['gaps'] for x in nominal_coverage),coverage_detail)
check('all_shared_source_constraints',all(x['differences'] is not None and max(abs(v) for v in x['differences'])<=.0001 for x in shared_source),{'edges':len(shared_source),'failed':[x for x in shared_source if x['differences'] is None or max(abs(v) for v in x['differences'])>.0001]})
tri_count=sum(len(geometry(o)['triangles']) for o in bpy.data.objects if o.type=='MESH');check('scene_budget',len(bpy.data.objects)<=3600 and tri_count<=400000,{'objects':len(bpy.data.objects),'evaluated_triangles':tri_count})
check('input_candidate_bytes_unchanged',sha(source)==I['candidate']['sha256'] and sha(candidate)==candidate_sha,{'source_sha256':sha(source),'candidate_sha256':sha(candidate)})
result={'candidate_sha256':candidate_sha,'checks':checks,'passed':all(x['passed'] for x in checks),'actual_target_geometry':g,'actual_source_geometry_sha256':digest(sourcebase),'provenance_coverage':{'actual_lower_triangles':len(lower),'lattice_points_per_triangle':28},'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'inherited_failures':'carrier06, base visual streaks, optics and emission unchanged; scoped technical pass cannot approve whole core'}
for name,data in [('check_t0',result),('lower_samples_t0',bottom),('top_samples_t0',top_samples)]: (RUN/'data'/(name+'.json')).write_text(json.dumps(data,indent=2))
print(json.dumps({'passed':result['passed'],'checks':[(x['name'],x['passed']) for x in checks],'seconds':result['seconds']}));sys.exit(0 if result['passed'] else 1)
