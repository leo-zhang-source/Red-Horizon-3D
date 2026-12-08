"""Author independent reopen regression. Exact complete contact certification remains C scope."""
import sys,time,json,math
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from common import *
import bmesh
START=time.monotonic();ensure_inputs();receipt=json.loads((RUN/'data/candidate_receipt.json').read_text());candidate=RUN/receipt['candidate'];assert sha(candidate)==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/P['base']));baseline=snap();sources,bvh,owners=shell()
bpy.ops.wm.open_mainfile(filepath=str(candidate));actual=snap();target=bpy.data.objects[P['target']];g=geom(target)
expected=set(baseline['objects'])-{P['legacy']}|{P['target']};checks={'objects':set(actual['objects'])==expected,'protected_objects':all(actual['objects'].get(n)==r for n,r in baseline['objects'].items() if n!=P['legacy']),'original_materials':all(actual['materials'].get(n)==r for n,r in baseline['materials'].items()),'worlds':actual['worlds']==baseline['worlds'],'presentation':all(actual[k]==baseline[k] for k in ['camera','render','world']),'target_parent':target.parent is None,'finite':all(math.isfinite(x) for v in g['vertices'] for x in v),'geometry_receipt':digest(g)==receipt['evaluated_geometry_sha256']}
e=target.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();bm=bmesh.new();bm.from_mesh(m);nonmanifold=sum(not edge.is_manifold for edge in bm.edges);bm.free();e.to_mesh_clear();checks['closed_manifold']=nonmanifold==0
areas=[];duplicates=0;keys=set();badnorm=0
for tri in g['triangles']:
 a,b,c=[Vector(g['vertices'][i]) for i in tri];areas.append((b-a).cross(c-a).length/2);key=tuple(sorted(tri));duplicates+=key in keys;keys.add(key)
checks['nondegenerate_triangles']=all(a>1e-12 for a in areas);checks['no_duplicate_index_triangles']=duplicates==0
bearing=receipt['bearing_evaluated_triangle_indices'];free=receipt['free_evaluated_triangle_indices'];checks['domain_partition']=not set(bearing)&set(free) and set(bearing)|set(free)==set(range(len(g['triangles'])))
gaps=[];missing=[]
for ti in bearing:
 tri=[Vector(g['vertices'][i]) for i in g['triangles'][ti]]
 for q in tri+[sum(tri,Vector())/3]:
  hit=bvh.ray_cast(Vector((q.x,q.y,2000)),Vector((0,0,-1)),4000)[0]
  if hit is None:missing.append(ti)
  else:gaps.append(q.z-hit.z)
checks['sampled_signed_contact']=not missing and bool(gaps) and min(gaps)>=0 and max(gaps)<=.02
anchors=json.loads((RUN/'data/preserved_upper_region.json').read_text())['anchors'];distances=[min((Vector(a['raw_vertex'])-Vector(v)).length for v in g['vertices']) for a in anchors]
write('data/author_check.json',{'candidate_sha256':receipt['sha256'],'checks':checks,'nonmanifold_edges':nonmanifold,'minimum_triangle_area':min(areas),'duplicate_index_triangles':duplicates,'bearing_samples':len(gaps),'min_signed_gap':min(gaps) if gaps else None,'max_signed_gap':max(gaps) if gaps else None,'upper_anchor_nearest_distances_m':distances,'contact_limit':'vertex/centroid spot check only; C must independently certify complete triangle domain and classification','visual':'pending','general_self_intersections':'not_certified','elapsed_seconds':time.monotonic()-START})
assert all(checks.values()),'Author check failed: '+str([k for k,v in checks.items() if not v]);print('P53_AUTHOR_REOPEN_SUBSET_PASS_NOT_STAGE_ACCEPTANCE',flush=True)
