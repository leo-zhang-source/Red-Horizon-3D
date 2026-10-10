import bpy,sys,json,time
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent.parent
start=time.monotonic();deps=bpy.context.evaluated_depsgraph_get();geometry={}
for o in bpy.context.scene.objects:
 use=o.get('module') not in [None,'presentation','reference','construction'] and o.type in ['MESH','EMPTY']
 o.select_set(use)
 if use and o.type=='MESH':
  ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();v=[ev.matrix_world@p.co for p in me.vertices]
  geometry[o.name]={'bounds_min':[min(p[i] for p in v) for i in range(3)],'bounds_max':[max(p[i] for p in v) for i in range(3)],'triangles':len(me.loop_triangles),'materials':[m.name for m in o.data.materials if m]};ev.to_mesh_clear()
(R/'data/export_expected.json').write_text(json.dumps(geometry,indent=2))
bpy.ops.export_scene.gltf(filepath=str(R/'exports/mantis_lux_exterior_v05.glb'),export_format='GLB',use_selection=True,export_apply=True,export_extras=True,export_animations=False,export_yup=True)
(R/'data/export_stats.json').write_text(json.dumps({'seconds':time.monotonic()-start,'mesh_objects':len(geometry),'bytes':(R/'exports/mantis_lux_exterior_v05.glb').stat().st_size,'coordinate_conversion':'Blender Z up -> glTF Y up','scope':'exterior detail pass; no collision / gameplay / animation clips'},indent=2))
