import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent.parent
bpy.context.view_layer.update();records={}
for o in bpy.data.objects:
 keep=o.get('module') in ['hull_armor','weapons'] or (o.get('module')=='core' and not o.name.startswith('core.wall.')) or o.name.startswith('core.rotor.')
 if keep:
  verts=[list(o.matrix_world@v.co) for v in o.data.vertices] if o.type=='MESH' else []
  records[o.name]={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix_world':[list(row) for row in o.matrix_world],'vertices':verts,'materials':[m.name for m in o.data.materials] if o.type=='MESH' else []}
(R/'data/source_scene_snapshot.json').write_text(json.dumps(records));print('SOURCE',bpy.app.version_string,len(bpy.data.objects),'PRESERVE_SCALED',len(records))
assert bpy.app.version_string=='5.2.1 LTS';assert 'hull.upper' in bpy.data.objects
