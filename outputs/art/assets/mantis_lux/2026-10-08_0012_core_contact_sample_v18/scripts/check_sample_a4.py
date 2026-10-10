"""Independent actual-geometry first-piece check. No build functions called, no model save."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from model_utils import *
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text());candidate=RUN/'workfiles/core_contact_a4.blend'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']));shell={o.name:evaluated(o) for o in bpy.data.objects if o.name in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']};shell_bv=bv(shell)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));original=snapshot();oldbrace=evaluated(bpy.data.objects['B14.core.brace.0'])[0]
bpy.ops.wm.open_mainfile(filepath=str(candidate));after=snapshot();manifest=json.loads((RUN/'data/scene_manifest_a4.json').read_text());allowed=set(I['module_ids']);new=set(after['objects'])-set(original['objects']);changed=[n for n in original['objects'] if n in after['objects'] and original['objects'][n]!=after['objects'][n]];missing=sorted(set(original['objects'])-set(after['objects']))
checks=[]
def check(name,ok,detail):checks.append({'name':name,'passed':bool(ok),'detail':detail})
check('non_target_exact',not missing and not(set(changed)-allowed),{'missing':missing,'changed':changed,'illegal_changes':sorted(set(changed)-allowed),'non_target_count':len(set(original['objects'])-allowed)})
check('new_ids_scoped',all(n.startswith(('B16.core.contact.','B16.core.band_backing.')) for n in new),sorted(new))
check('original_materials_world',all(after['materials'].get(n)==v for n,v in original['materials'].items()) and after['worlds']==original['worlds'],'compared all original material node values/links and worlds')
meshes={o.name:evaluated(o) for o in bpy.data.objects if o.type=='MESH'};target_names=allowed|new
# Boundary/edge valence and evaluated zero-area triangles.
topology=[]
for n in sorted(target_names):
 v,f,tr=meshes[n];edges={}
 for face in f:
  for a,b in zip(face,face[1:]+face[:1]):e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1
 zero=sum((Vector(v[t[1]])-Vector(v[t[0]])).cross(Vector(v[t[2]])-Vector(v[t[0]])).length<2e-8 for t in tr)
 topology.append({'object':n,'nonmanifold_edges':sum(x!=2 for x in edges.values()),'zero_area_triangles':zero,'triangles':len(tr),'bad_edge_coordinates':[[v[a],v[b]] for (a,b),count in edges.items() if count!=2][:24]})
check('solid_topology',all(x['nonmanifold_edges']==0 and x['zero_area_triangles']==0 for x in topology),topology)
check('budget',len(bpy.data.objects)<=3600 and sum(len(g[2]) for g in meshes.values())<=400000,{'objects':len(bpy.data.objects),'evaluated_triangles':sum(len(g[2]) for g in meshes.values())})
check('root_XY',list(bpy.data.objects['B14.core.root'].matrix_world.translation)[:2]==[0,-67.5],list(bpy.data.objects['B14.core.root'].matrix_world.translation))
base_names=['B14.core.base.05','B14.core.base.06'];base_tree=bv({n:meshes[n] for n in base_names});bottom=[]
# All actual downward-facing evaluated triangles: side walls are vertical, so no nominal envelope shortcut.
for n in base_names+sorted(x for x in new if x.startswith('B16.core.contact.')):
 v,f,tr=meshes[n];tree=shell_bv if n in base_names else base_tree
 for index,t in enumerate(tr):
  pp=[Vector(v[i]) for i in t];normal=(pp[1]-pp[0]).cross(pp[2]-pp[0])
  if normal.z>=-1e-6:continue
  positions=pp+[(pp[0]+pp[1]+pp[2])/3,(pp[0]+pp[1])/2,(pp[1]+pp[2])/2,(pp[2]+pp[0])/2]
  for p in positions:
   q,no,ix,dist=tree[0].ray_cast(Vector((p.x,p.y,1000)),Vector((0,0,-1)),2000)
   bottom.append({'object':n,'triangle':index,'point':list(p),'hit_object':tree[1][ix] if q is not None else None,'signed_gap':p.z-q.z if q is not None else None})
check('bearing_bottom_faces',len(bottom)>0 and all(x['signed_gap'] is not None and abs(x['signed_gap'])<=.02 for x in bottom),{'sample_count':len(bottom),'missing_hits':sum(x['signed_gap'] is None for x in bottom),'gap_min':min(x['signed_gap'] for x in bottom if x['signed_gap'] is not None),'gap_max':max(x['signed_gap'] for x in bottom if x['signed_gap'] is not None)})
# Finite, explicitly declared real brace load patches. Free spans are not tested as bearing.
brace_tree=bv({'B14.core.brace.0':meshes['B14.core.brace.0']});patches=[]
for kind,stations,targets in [('inner',[113.5,115.25,117,118.75,120.5],['B14.core.basin.05','B14.core.basin.06']),('shoulder',[125,133,141,149,157],['B14.core.pressure.05','B14.core.pressure.06']),('outer',[185.5,187,188.5,190,191.5],['B16.core.contact.outer.-1','B16.core.contact.outer.1'])]:
 tree=bv({n:meshes[n] for n in targets})
 for x in [-10,-7.5,-4.5,-2.5,2.5,4.5,7.5,10]:
  for r in stations:
   y=-67.5+(r if kind=='outer' else math.sqrt(r*r-x*x));p,no,ix,dist=brace_tree[0].ray_cast(Vector((x,y,150)),Vector((0,0,1)),200);q,n,ind,d=tree[0].ray_cast(Vector((x,y,350)),Vector((0,0,-1)),200)
   patches.append({'patch':kind,'xy':[x,y],'actual_underside':list(p) if p is not None else None,'actual_target':list(q) if q is not None else None,'gap':p.z-q.z if p is not None and q is not None else None})
check('brace_three_bearing_patches',all(x['gap'] is not None and abs(x['gap'])<=.02 for x in patches),{'samples':len(patches),'missing':sum(x['gap'] is None for x in patches),'gap_min':min(x['gap'] for x in patches if x['gap'] is not None),'gap_max':max(x['gap'] for x in patches if x['gap'] is not None)})
# Footprint/world extents protect old support layout; changed backing must remain inside old core footprint.
nowbrace=meshes['B14.core.brace.0'][0]
box=lambda v:[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]]
ob=box(oldbrace);nb=box(nowbrace)
check('brace_footprint_not_expanded',all(nb[0][i]>=ob[0][i]-.0001 and nb[1][i]<=ob[1][i]+.0001 for i in [0,1]),{'old':ob,'new':nb})
shoe_vertices=[p for n,g in meshes.items() if n.startswith('B16.core.contact.outer.') for p in g[0]]
shoe_box=box(shoe_vertices)
check('outer_shoe_original_footprint',all(shoe_box[0][i]>=ob[0][i]-.001 and shoe_box[1][i]<=ob[1][i]+.001 for i in [0,1]),{'original_brace':ob,'shoe':shoe_box})
check('base_radius_preserved',all(abs(max(math.hypot(p[0],p[1]+67.5) for p in meshes[n][0])-193)<.001 for n in base_names),'r193')
check('emitter_original_geometry_preserved',all(after['objects'][n]==original['objects'][n] for n in ['B14.core.emitter.05','B14.core.emitter.06']),'full evaluated geometry and object record')
check('protected_optics_and_other_braces',all(after['objects'][n]==original['objects'][n] for n in original['objects'] if n.startswith('B14.core.') and n not in allowed),'all non-target core objects exact')
# Detect actual surface crossings between changed mechanical parts; near-contact alone cannot hide interpenetration.
crossings=[]
new_braces=['B14.core.brace.0','B14.core.brace.inset.0']
for name in new_braces:
 tree=bv({name:meshes[name]})
 others=[n for n in target_names if n!=name]
 for n in others:
  hits=tree[0].overlap(bv({n:meshes[n]})[0])
  if hits:crossings.append({'a':name,'b':n,'triangle_crossings':len(hits),'example_triangle_coordinates':[[[meshes[name][0][i] for i in meshes[name][2][a]], [meshes[n][0][i] for i in meshes[n][2][b]]] for a,b in hits[:8]]})
check('brace_structural_surface_crossings',not crossings,crossings)
# Report finite emitter test without making it a first-piece gate; whole-ring functionality is explicitly unresolved.
all_parts={n:g for n,g in meshes.items() if not n.startswith('B14.core.emitter.')};all_parts.update(shell);whole=bv(all_parts);rays=[]
for k in [5,6]:
 a0=math.tau*(k+.025)/24+.015;a1=math.tau*(k+.975)/24-.015
 for j in range(25):
  a=a0+(a1-a0)*j/24
  for z in [243.05,246,248.95]:
   p=Vector((165.02*math.cos(a),-67.5+165.02*math.sin(a),z));q,n,idx,dist=whole[0].ray_cast(p,Vector((math.cos(a),math.sin(a),0)),300);rays.append({'a_deg':math.degrees(a),'z':z,'hit':whole[1][idx] if q is not None else None,'distance':dist})
# Structural backing load interfaces use actual ray-intersections on each side of the gap.
backing_contacts=[]
for k in [5,6]:
 carrier=bv({'carrier':meshes['B16.core.contact.carrier.%02d'%k]});back=bv({'backing':meshes['B16.core.band_backing.%02d'%k]});pressure=bv({'pressure':meshes['B14.core.pressure.%02d'%k]});emit=bv({'emitter':meshes['B14.core.emitter.%02d'%k]})
 a0=math.tau*(k+.025)/24+.02;a1=math.tau*(k+.975)/24-.02
 for j in range(5):
  a=a0+(a1-a0)*(j+.5)/5
  for r in [153,156,160]:
   x=r*math.cos(a);y=-67.5+r*math.sin(a)
   def zz(tree,start,direction):
    p,n,i,d=tree[0].ray_cast(Vector((x,y,start)),Vector((0,0,direction)),100)
    return p.z if p is not None else None
   interfaces=[('carrier_to_backing',zz(carrier,240,-1),zz(back,238,1)),('backing_to_pressure',zz(back,260,-1),zz(pressure,250,1)),('emitter_lower_shelf',zz(back,243.001,-1),zz(emit,242,1)),('emitter_upper_shelf',zz(emit,250,-1),zz(back,248.999,1))]
   for kind,lo,hi in interfaces:backing_contacts.append({'sector':k,'kind':kind,'xy':[x,y],'lower_z':lo,'upper_z':hi,'gap':hi-lo if lo is not None and hi is not None else None})
check('backing_load_interfaces',all(x['gap'] is not None and abs(x['gap'])<=.02 for x in backing_contacts),{'samples':len(backing_contacts),'missing':sum(x['gap'] is None for x in backing_contacts),'gap_min':min(x['gap'] for x in backing_contacts if x['gap'] is not None),'gap_max':max(x['gap'] for x in backing_contacts if x['gap'] is not None)})
result={'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'checks':checks,'passed':all(x['passed'] for x in checks),'bottom_contact_samples':bottom,'brace_patch_samples':patches,'backing_contact_samples':backing_contacts,'local_emission_rays':rays,'local_emission_blocked':sum(x['hit'] is not None for x in rays),'emission_functional_acceptance':False,'known_context_defects':['R3 missing22 remains B_SURFACE responsibility','unchanged optics and other core sectors remain rejected','local first-piece is not whole-module acceptance'],'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(RUN/'data/check_a4.json').write_text(json.dumps(result,indent=2));print(json.dumps({'passed':result['passed'],'checks':[(x['name'],x['passed']) for x in checks],'emission_blocked':result['local_emission_blocked'],'seconds':result['seconds']}));
if not result['passed']:raise SystemExit(1)
