import bpy,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
manifest=json.loads((B/'data/input_manifest.json').read_text())
assert Path(bpy.data.filepath).resolve()==Path(manifest['art_input']).resolve()
dg=bpy.context.evaluated_depsgraph_get()
def bounds(o):
    e=o.evaluated_get(dg)
    if o.type not in {'MESH','CURVE','FONT','SURFACE'}: return None
    pts=[e.matrix_world@Vector(c) for c in e.bound_box]
    return {'min':[min(p[i] for p in pts) for i in range(3)],'max':[max(p[i] for p in pts) for i in range(3)]}
objects=[]
for o in bpy.data.objects:
    d={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'matrix_world':[list(r) for r in o.matrix_world],'bounds':bounds(o),'hidden_render':o.hide_render,'materials':[m.name for m in o.data.materials if m] if hasattr(o.data,'materials') else []}
    if o.type=='CURVE': d['splines']=[{'type':s.type,'points':[list(p.co) for p in (s.bezier_points if s.type=='BEZIER' else s.points)]} for s in o.data.splines]
    objects.append(d)
report={'source':bpy.data.filepath,'blender':bpy.app.version_string,'actions':list(bpy.data.actions.keys()),'objects':objects,'units':bpy.context.scene.unit_settings.system,'meters_per_unit':bpy.context.scene.unit_settings.scale_length}
(B/'data/source_audit.json').write_text(json.dumps(report,indent=2))
for d in objects:
    n=d['name']
    if n.startswith(('MaintenancePlatform_Access','MaintenancePlatform_Port_Deck','PowerCable','Aircraft_ServiceSocket','Robot_Pivot','Robot_ArmSegment','Robot_ServiceBase','Robot_RotaryBase','Review_Door','Aircraft_Cockpit','Aircraft_Canopy','Aircraft_WheelChock')):
        print(n,d['type'],'parent=',d['parent'],'bounds=',d['bounds'])
print('AUDIT_SUMMARY',len(objects),'objects',len(report['actions']),'actions')
