import bpy,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(B.parent/'2026-09-07_1826_exhaust_cannon_detail_v05/models/Red_Horizon_ARES07_Aircraft_v05.blend'))
out={}
for o in bpy.data.collections['Aircraft'].all_objects:
 if o.type!='MESH':continue
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 out[o.name]={'loc':list(o.location),'dims':list(o.dimensions),'bounds':[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]],'verts':[list(v) for v in vs] if len(vs)<100 else [],'materials':[m.name for m in o.data.materials],'faces':[list(p.vertices) for p in o.data.polygons] if len(vs)<100 else []}
(B/'data/aircraft.json').write_text(json.dumps(out,indent=2))
(B/'data/cameras.json').write_text(json.dumps({o.name:{'loc':list(o.location),'rot':list(o.rotation_euler),'lens':o.data.lens} for o in bpy.data.objects if o.type=='CAMERA'},indent=2))
print(B)
