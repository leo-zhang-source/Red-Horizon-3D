"""Read-only final evaluated module manifest, dependencies, actual web sections."""
from pathlib import Path
import bpy,json,hashlib,math
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());candidate=Path(bpy.data.filepath);label=candidate.stem.split('_')[-1]
objects=[];sections=[]
for o in bpy.data.objects:
 if o.name not in I['allowed_ids'] and not o.name.startswith('B15.laser.support.'):continue
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@q.co for q in m.vertices];tri=[tuple(t.vertices) for t in m.loop_triangles]
 objects.append({'id':o.get('asset_id',o.name),'name':o.name,'parent':o.parent.name if o.parent else None,'matrix_world':[list(r) for r in o.matrix_world],'materials':[x.name if x else None for x in o.data.materials],'used_material_indices':sorted(set(p.material_index for p in m.polygons)),'bounds':[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]],'vertices':len(v),'triangles':len(tri),'modifiers':[x.type for x in o.modifiers]})
 if o.name.startswith('B15.laser.support.'):
  assert len(v)==8,'Web section implementation expects actual 8-corner prism'
  c0=sum(v[:4],Vector())/4;c1=sum(v[4:],Vector())/4;c=(c0+c1)/2;n=(c1-c0).normalized();points={}
  for t in tri:
   for ia,ib in zip(t,t[1:]+t[:1]):
    a,b=v[ia],v[ib];da=(a-c).dot(n);db=(b-c).dot(n)
    if da*db<0:
     p=a+(b-a)*(da/(da-db));points[tuple(round(x,5) for x in p)]=p
  u=Vector((1,0,0));u=(u-n*u.dot(n)).normalized();w=n.cross(u);xy=[((p-c).dot(u),(p-c).dot(w)) for p in points.values()];xy.sort(key=lambda a:math.atan2(a[1],a[0]));area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(xy,xy[1:]+xy[:1])))/2
  sections.append({'object':o.name,'cut_center':list(c),'plane_normal':list(n),'actual_midsection_area_m2':area,'width_m':max(a[0] for a in xy)-min(a[0] for a in xy),'depth_m':max(a[1] for a in xy)-min(a[1] for a in xy),'polygon_uv':xy,'scope':'actual evaluated middle cross-section; not stress/structural certification or minimum along entire member'})
 e.to_mesh_clear()
out={'candidate':str(candidate.relative_to(ROOT)),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'collection':'B19_MAIN_SUPPORT','objects':objects,'web_sections':sections,'reference_only_objects':[o.name for o in bpy.data.objects if o.name not in [x['name'] for x in objects]],'external_missing_images':[im.filepath for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()],'supply_note':'Axle has real 2.5m radius hollow bore; center-to-U conduit routing is reserved path, not a complete installed conduit.'}
(RUN/'data'/('scene_manifest_'+label+'.json')).write_text(json.dumps(out,indent=2));print('MODULE_OBJECTS',len(objects),'SECTIONS',json.dumps(sections),'MISSING_DEPENDENCIES',out['external_missing_images'])
