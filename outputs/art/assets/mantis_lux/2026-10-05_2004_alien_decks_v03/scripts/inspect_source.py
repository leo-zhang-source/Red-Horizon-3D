import sys,json,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update();records={}
for o in bpy.data.objects:
 if o.get('module') in ['hull_upper','hull_lower','hull_armor','weapons','laser','flight','interior_roofs','core','mechanisms']:
  records[o.name]={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(v) for v in o.matrix_world],'vertices':[list(v.co) for v in o.data.vertices] if o.type=='MESH' else [],'faces':[list(p.vertices) for p in o.data.polygons] if o.type=='MESH' else [],'materials':[m.name for m in o.data.materials] if o.type=='MESH' else []}
(RUN/'data/protected_scene.json').write_text(json.dumps(records))
print('ACTUAL_VERSION',bpy.app.version_string,'objects',len(bpy.data.objects),'protected',len(records))
for name in ['hull.lower','core.floor','core.column','core.containment','core.reactor']:
 o=bpy.data.objects.get(name)
 if o:print(name,list(o.location),list(o.dimensions))
print('CORE',[(o.name,list(o.dimensions)) for o in bpy.data.objects if o.get('module')=='core' and not o.name.startswith('core.wall')])
ob=bpy.data.objects['hull.lower'];bvh=BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],[list(p.vertices) for p in ob.data.polygons]);probes=[]
for x in [-510,-400,-290,-180,-110]:
 for y in [-335,-200,-60,50]:
  hit=bvh.ray_cast(Vector((x,y,-35)),Vector((0,0,-1)),300);probes.append({'xy':[x,y],'z':hit[0].z if hit[0] else None})
(RUN/'data/hull_support_probes.json').write_text(json.dumps(probes,indent=2));print('SUPPORT_PROBES',probes)
assert bpy.app.version_string=='5.2.1 LTS'
