import bpy,bmesh,os,json,hashlib,math,ast
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
RUN_DIR=os.path.dirname(SCRIPT_DIR)
DATA_DIR=os.path.join(RUN_DIR,'data')
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
manifest=json.load(open(os.path.join(DATA_DIR,'change_manifest.json')))
checks=[]
def check(n,ok,detail):checks.append({'check':n,'pass':bool(ok),'detail':detail});print('PASS' if ok else 'FAIL',n,str(detail)[:1400],flush=True)
check('Original file unchanged',hashlib.sha256(open(manifest['source'],'rb').read()).hexdigest()==manifest['source_sha256'],manifest['source_sha256'])
check('No ScaleHuman objects',not any(o.name.startswith('ScaleHuman_') for o in bpy.data.objects),[o.name for o in bpy.data.objects if o.name.startswith('ScaleHuman_')])
check('Shared cockpit glass retained',bpy.data.objects['Aircraft_CanopyGlass'].data.materials[0].name=='Glass | cockpit blue black',bpy.data.materials['Glass | cockpit blue black'].users)
# Build closed triangulated evaluated geometry for true surface intersection tests.
cache={}
def geo(o):
 if o.name in cache:return cache[o.name]
 ev=o.evaluated_get(dg);me=ev.to_mesh()
 if not me:return None
 me.calc_loop_triangles();verts=[o.matrix_world@v.co for v in me.vertices];tris=[tuple(t.vertices) for t in me.loop_triangles]
 ev.to_mesh_clear()
 if not tris:return None
 result=(verts,tris,BVHTree.FromPolygons(verts,tris,all_triangles=True,epsilon=0))
 cache[o.name]=result;return result
v,t,glass_bvh=geo(bpy.data.objects['Aircraft_CanopyGlass'])
bm=bmesh.new();bm.from_mesh(bpy.data.objects['Aircraft_CanopyGlass'].evaluated_get(dg).to_mesh());volume=bm.calc_volume(signed=True);bad=sum(not e.is_manifold for e in bm.edges);bm.free()
check('Glass is closed with outward normals',bad==0 and volume>0,{'nonmanifold_edges':bad,'signed_volume':volume})
dup=len(t)-len(set(tuple(sorted(a)) for a in t));check('No duplicate glass triangles',dup==0,dup)
self_pairs=[(a,b) for a,b in glass_bvh.overlap(glass_bvh) if a<b and not(set(t[a])&set(t[b]))]
check('No glass self intersections',not self_pairs,{'pairs':len(self_pairs),'examples':self_pairs[:12]})
for name in ['Aircraft_Main','Aircraft_CanopyArmoredFrame','Aircraft_CanopyCenterSpine','Aircraft_CanopyRearHoop','Aircraft_Canopy_AftSealFrame']:
 other=geo(bpy.data.objects[name]);hits=glass_bvh.overlap(other[2])
 check('Glazing clearance / '+name,not hits,{'triangle_intersections':len(hits)})
# Test both existing curves against the actual evaluated geometry of all solid scene objects.
for name,allowed in [('PowerCable_ToAircraft',{'Aircraft_ServiceSocketBoot','Aircraft_ServiceSocketPlug','ServicePower_StrainRelief'}),('Damage_HangingPowerCable',{'Damage_CableJunctionGland'})]:
 vv,tt,bvh=geo(bpy.data.objects[name]);hits={}
 lo=Vector(tuple(min(v[i] for v in vv) for i in range(3)));hi=Vector(tuple(max(v[i] for v in vv) for i in range(3)))
 for o in s.objects:
  if o.name==name or o.name in allowed or o.hide_render or o.type not in {'MESH','CURVE'}:continue
  bc=[o.matrix_world@Vector(c) for c in o.bound_box]
  if any(max(c[i] for c in bc)<lo[i]-.01 or min(c[i] for c in bc)>hi[i]+.01 for i in range(3)):continue
  data=geo(o)
  if data:
   pairs=bvh.overlap(data[2])
   if pairs:hits[o.name]=len(pairs)
 check(name+' solid clearance',not hits,hits)
 check(name+' above floor',lo.z>=-.001,{'lowest_surface_z':lo.z,'radius':bpy.data.objects[name].data.bevel_depth})
# Aircraft outer extent must retain original 10.8 x 11.5 x 4.65 metre envelope.
points=[o.matrix_world@Vector(v) for o in bpy.data.collections['Aircraft'].objects if o.type=='MESH' and not o.hide_render for v in o.bound_box]
bounds=[[min(v[i] for v in points) for i in range(3)],[max(v[i] for v in points) for i in range(3)]]
before=manifest['before_bounds'];deltas=[[bounds[j][i]-before[j][i] for i in range(3)] for j in range(2)]
check('Aircraft silhouette bounds unchanged',max(abs(a) for row in deltas for a in row)<.015,{'before':before,'after':bounds,'delta':deltas})
check('Surroundings preserved during edit',not manifest['untouched_violations'],manifest['untouched_violations'])
fn=next(n for n in ast.parse(open(os.path.join(SCRIPT_DIR,'refine_aircraft.py')).read()).body if isinstance(n,ast.FunctionDef) and n.name=='fingerprint')
exec(compile(ast.Module(body=[fn],type_ignores=[]),'fingerprint','exec'),globals())
allowed=set(manifest['allowed_modified'])
changed=[n for n,h in manifest['original_fingerprints'].items() if n not in allowed and (n not in bpy.data.objects or fingerprint(bpy.data.objects[n])!=h)]
check('Reopened file: protected objects identical',not changed,changed)
previous=json.load(open(os.path.join(DATA_DIR,'before_inspection.json')))['materials']['Glass | control room']['principled']
node=bpy.data.materials['Glass | control room'].node_tree.nodes.get('Principled BSDF')
current={i.name:i.default_value if isinstance(i.default_value,(int,float,str)) else list(i.default_value) for i in node.inputs if hasattr(i,'default_value')}
check('Reopened file: control room glass identical',current==previous,[] if current==previous else 'Material mismatch')
# Reuse the existing project route / stairs / doorway checks on this saved revision.
source=bpy.data.texts['audit_hangar.py'].as_string()
source=source.replace("OUT=os.path.join(ROOT,'输出')","OUT="+repr(DATA_DIR))
ns={'__file__':os.path.join(SCRIPT_DIR,'legacy_route_audit.py'),'__name__':'__audit__'}
exec(compile(source,'embedded_route_audit','exec'),ns)
legacy=json.load(open(os.path.join(DATA_DIR,'geometry_audit.json')))
check('All original geometric routes and stairs',legacy['passed'],[c['check'] for c in legacy['checks'] if not c['pass_check']])
tris=sum(len(geo(o)[1]) for o in s.objects if o.type=='MESH' and not o.hide_render and geo(o))
report={'passed':all(c['pass'] for c in checks),'checks':checks,'aircraft_objects':len(bpy.data.collections['Aircraft'].objects),'scene_triangles':tris,'file':bpy.data.filepath}
json.dump(report,open(os.path.join(DATA_DIR,'refinement_validation.json'),'w'),indent=2)
print('REFINEMENT_VALIDATION',report['passed'],report['aircraft_objects'],tris,flush=True)
