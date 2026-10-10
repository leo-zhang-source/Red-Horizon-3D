import sys,hashlib,time,collections
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from snapshot import object_record,material_record
start=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/blockout_surface_v2.blend'));bpy.context.view_layer.update()
src=json.loads((RUN/'data/source_snapshot.json').read_text());contract=json.loads((RUN/'data/task_contract.json').read_text());checks=[]
def check(n,p,detail=None):checks.append({'name':n,'passed':bool(p),'detail':detail})
def record(o):
    d=object_record(o);d['hide_render']=o.hide_render;d['hide_viewport']=o.hide_viewport
    if o.type=='CAMERA':d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
    if o.type=='LIGHT':d['light']=[o.data.type,o.data.energy,list(o.data.color)]
    return d
def eq(a,b):
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):return abs(a-b)<=1e-5
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(eq(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(eq(x,y) for x,y in zip(a,b))
    return a==b
changed=[]
for n in contract['protected_source_objects']:
    o=bpy.data.objects.get(n)
    if o is None or not eq(record(o),src['objects'][n]):changed.append(n)
check('Protected geometry, transforms, parents, materials, cameras and lights unchanged',not changed,{'count':len(contract['protected_source_objects']),'changed':changed})
matdiff=[n for n,v in src['materials'].items() if bpy.data.materials.get(n) is None or not eq(material_record(bpy.data.materials[n]),v)]
check('Original material nodes and world unchanged',not matdiff and eq(material_record(bpy.context.scene.world),src['world']),matdiff)
remaining=[n for n in contract['removed_source_objects'] if bpy.data.objects.get(n)]
check('All replaced source objects absent',not remaining,remaining)
check('No maintenance or radiator objects',not any(o.name.startswith(('ext.belly_service.','ext.radiator.')) or o.name.startswith('bo.') and any(k in o.name for k in ['service','radiator','louver','cover']) for o in bpy.data.objects))
check('Exactly two turrets, two emitter barrels each',all(bpy.data.objects.get(f'bo.turret.{i}.root') and all(bpy.data.objects.get(f'bo.turret.{i}.barrel.{s}') for s in [-1,1]) for i in range(2)) and len([o for o in bpy.data.objects if o.name.startswith('bo.turret.') and o.name.endswith('.root')])==2)
check('Eight swept fin meshes',len([o for o in bpy.data.objects if o.name.startswith('bo.fin.') and o.type=='MESH'])==8)
check('Two propulsion roots and aft axis',all(bpy.data.objects.get(f'bo.drive.{s}.root') and list(bpy.data.objects[f'bo.drive.{s}.root']['exhaust_axis_world'])==[0,-1,0] for s in [-1,1]))
check('Propulsion exit actual width 160m',all(abs(bpy.data.objects[f'bo.drive.{s}.lip'].dimensions.x-160)<.001 for s in [-1,1]))
check('Original turret anchors retained',all((bpy.data.objects[f'bo.turret.{i}.root'].matrix_world.translation-Vector(loc)).length<.001 for i,loc in enumerate(contract['hard_requirements']['turret_anchors'])))
check('Original main laser anchor retained',(bpy.data.objects['bo.laser.root'].matrix_world.translation-Vector((0,-650,30))).length<.001)
check('Articulation hierarchy yaw then pitch',all(bpy.data.objects[p+'.pitch'].parent==bpy.data.objects[p+'.yaw'] and bpy.data.objects[p+'.yaw'].parent==bpy.data.objects[p+'.root'] for p in ['bo.laser','bo.turret.0','bo.turret.1']))
check('Core original XY retained',list(bpy.data.objects['bo.core.root'].location)[:2]==[0,-67.5])
core=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('bo.core.')];pts=[o.matrix_world@Vector(v) for o in core for v in o.bound_box]
check('Core has real vertical relief and target top',max(p.z for p in pts)-min(p.z for p in pts)>70 and abs(max(p.z for p in pts)-290)<.01,{'min_z':min(p.z for p in pts),'max_z':max(p.z for p in pts)})
check('Separate core barrage marker and laser aperture',bpy.data.objects['bo.core.ring_origin'].parent.name=='bo.core.root' and bpy.data.objects['bo.laser.emitter'].parent.name=='bo.laser.pitch')
topology=[];nonfinite=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith('bo.'):continue
    if any(not math.isfinite(v) for p in o.data.vertices for v in p.co):nonfinite.append(o.name)
    if o.name.endswith('.throat'):continue # Emissive planar disk, intentional single surface.
    bm=bmesh.new();bm.from_mesh(o.data)
    if any(not e.is_manifold for e in bm.edges):
        topology.append(o.name)
        print('TOPOLOGY_DETAIL',o.name,[(len(e.link_faces),[list(v.co) for v in e.verts]) for e in bm.edges if not e.is_manifold],flush=True)
    bm.free()
check('Coarse solid meshes manifold except deliberate emissive faces',not topology,topology)
check('All new vertices finite',not nonfinite,nonfinite)
new=[o for o in bpy.data.objects if o.name.startswith('bo.')];ids=[o.get('asset_id') for o in new]
check('Stable new IDs unique',len(ids)==len(set(ids)) and all(ids))
tri=0
for o in bpy.data.objects:
    if o.type=='MESH':
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles);e.to_mesh_clear()
check('Object and geometry budgets',len(new)<=400 and tri<=1000000,{'new_objects':len(new),'scene_triangles':tri})
missing=[]
for im in bpy.data.images:
    if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).is_file():missing.append(im.filepath)
check('External image dependencies resolve',not missing,missing)
result={'passed':all(c['passed'] for c in checks),'scope':'A author check, not C or user acceptance','checks':checks,'seconds':time.monotonic()-start,'candidate_sha256':hashlib.sha256((RUN/'workfiles/blockout_surface_v2.blend').read_bytes()).hexdigest(),'motion_note':'hierarchy only; no full travel/animation acceptance'}
(RUN/'data/check_surface_v2.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('CHECK_RESULT',json.dumps({'passed':result['passed'],'count':len(checks),'failed':[c for c in checks if not c['passed']]}))
if not result['passed']:raise RuntimeError('Blockout check failed; see check_reopen.json')
