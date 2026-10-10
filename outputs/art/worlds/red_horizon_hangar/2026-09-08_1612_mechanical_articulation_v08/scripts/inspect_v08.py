import bpy,json,hashlib,shutil
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];S=B.parent/'2026-09-08_0759_material_surface_refinement_v07/models/Red_Horizon_ARES07_Aircraft_v07.blend';D=B/'models/Red_Horizon_ARES07_Aircraft_v08.blend'
shutil.copy2(S,D);bpy.ops.wm.open_mainfile(filepath=str(D));bpy.context.view_layer.update();out={'source':str(S),'output':str(D),'hash':hashlib.sha256(S.read_bytes()).hexdigest(),'objects':{}}
for o in bpy.data.objects:
 d={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(r) for r in o.matrix_world],'loc':list(o.location),'collections':[c.name for c in o.users_collection],'materials':[m.name for m in o.data.materials] if hasattr(o.data,'materials') else []}
 if o.type=='MESH':
  vs=[o.matrix_world@v.co for v in o.data.vertices];d['bounds']=[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]];d['verts']=[list(v) for v in vs] if len(vs)<110 else [];d['faces']=[list(p.vertices) for p in o.data.polygons] if len(vs)<110 else [];d['rawhash']=hashlib.sha256(repr(([tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])).encode()).hexdigest()
 if o.type=='CURVE':d['splines']=[{'type':sp.type,'bezier':[list(o.matrix_world@p.co) for p in sp.bezier_points],'points':[list(o.matrix_world@Vector(p.co[:3])) for p in sp.points]} for sp in o.data.splines]
 out['objects'][o.name]=d
(B/'data/source_objects.json').write_text(json.dumps(out,indent=2));print(len(out['objects']))
