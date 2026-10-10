import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
manifest=json.loads((B/'data/input_manifest.json').read_text())
assert Path(bpy.data.filepath).resolve()==Path(manifest['art_input']).resolve()
original=list(bpy.data.objects)
worlds={o.name:o.matrix_world.copy() for o in original}
def empty(name):
    o=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(o);return o
roots={n:empty(n) for n in ['Aircraft_Root_Gameplay','Hangar_Static_Root','ChargingCable_Root','WheelChocks_Root','Robot_Service_Root','Maintenance_Root']}
plug_names={'Aircraft_ServiceSocketPlug','Aircraft_ServiceSocketBoot','Aircraft_ServiceSocketLockRing'}
def group(o):
    n=o.name
    if o.type in {'LIGHT','CAMERA'}:return 'Hangar_Static_Root'
    if n.startswith('Aircraft_WheelChock'):return 'WheelChocks_Root'
    if n=='Aircraft_RemovedEngineCowl':return 'Hangar_Static_Root'
    if n in plug_names or n=='PowerCable_ToAircraft':return 'ChargingCable_Root'
    if n.startswith('Aircraft_'):return 'Aircraft_Root_Gameplay'
    if n.startswith('Robot_'):return 'Robot_Service_Root'
    if n.startswith('MaintenancePlatform_'):return 'Maintenance_Root'
    return 'Hangar_Static_Root'
assignments={o.name:group(o) for o in original}
for o in original:
    o['source_object_name']=o.name
    if o.parent is None or assignments.get(o.parent.name)!=group(o):
        m=worlds[o.name];o.parent=roots[group(o)];o.matrix_world=m
bpy.context.view_layer.update()
error=max(max(abs(o.matrix_world[r][c]-worlds[o.name][r][c]) for r in range(4) for c in range(4)) for o in original)
assert error<1e-5,error
# Evaluate real vertices, not curve handle bounds or rotated object boxes.
dg=bpy.context.evaluated_depsgraph_get()
records={}
for o in original:
    if o.type not in {'MESH','CURVE','FONT','SURFACE'}:continue
    e=o.evaluated_get(dg);mesh=e.to_mesh()
    pts=[e.matrix_world@v.co for v in mesh.vertices]
    if pts:
        records[o.name]={'min':[min(p[i] for p in pts) for i in range(3)],'max':[max(p[i] for p in pts) for i in range(3)]}
    e.to_mesh_clear()
air=[v for n,v in records.items() if assignments[n]=='Aircraft_Root_Gameplay']
lo=[min(v['min'][i] for v in air) for i in range(3)];hi=[max(v['max'][i] for v in air) for i in range(3)]
lights=[]
for o in original:
    if o.type=='LIGHT':lights.append({'name':o.name,'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'matrix_world':[list(r) for r in o.matrix_world]})
landmarks={n:v for n,v in records.items() if n.startswith(('MaintenancePlatform_Access_TreadModule','MaintenancePlatform_Port_Deck','PowerCable','Aircraft_ServiceSocket','Robot_Pivot','Robot_ArmSegment','Robot_ServiceBase','Review_Door','Aircraft_Cockpit_SeatBase','Aircraft_WheelChock'))}
report={'source':manifest['art_input'],'input_sha256':manifest['sha256'][manifest['art_input']],'original_object_count':len(original),'original_actions':len(bpy.data.actions),'world_matrix_max_error':error,'assignments':assignments,'evaluated_bounds':records,'landmarks_blender':landmarks,'aircraft_bounds_blender':{'min':lo,'max':hi,'size':[hi[i]-lo[i] for i in range(3)]},'blender_to_godot':'(x,y,z) -> (x,z,-y); forward Blender -Y becomes Godot +Z','lights':lights}
(B/'data/gameplay_structure.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v06_gameplay.blend'))
# Keep original Blender shaders in the saved workfile. Only unsupported linked
# base colors receive a source-material fallback in this interchange export.
fallback=[]
for m in bpy.data.materials:
    if not m.use_nodes:continue
    bsdf=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bsdf and bsdf.inputs['Base Color'].is_linked:
        fallback.append({'material':m.name,'fallback_rgba':list(m.diffuse_color)})
        for link in list(bsdf.inputs['Base Color'].links):m.node_tree.links.remove(link)
        bsdf.inputs['Base Color'].default_value=m.diffuse_color
# Review volumes/cameras/lights are reference data, not solid game objects.
bpy.ops.object.select_all(action='DESELECT')
exported=[]
for o in bpy.data.objects:
    if o.type in {'MESH','CURVE','FONT','SURFACE','EMPTY'} and not o.name.startswith('Review_') and not o.hide_render:
        o.select_set(True);exported.append(o.name)
bpy.ops.export_scene.gltf(filepath=str(B/'exports/Red_Horizon_ARES07_v06_gameplay.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_extras=True)
(B/'data/export_manifest.json').write_text(json.dumps({'exported_objects':exported,'material_fallbacks':fallback,'actions':0,'source_matrix_error':error,'aircraft_bounds':report['aircraft_bounds_blender']},indent=2))
print('BUILD_RESULT',json.dumps({'source_objects':len(original),'exported_objects':len(exported),'aircraft_objects':sum(v=='Aircraft_Root_Gameplay' for v in assignments.values()),'aircraft_size':report['aircraft_bounds_blender']['size'],'matrix_error':error,'material_fallbacks':len(fallback)}))
