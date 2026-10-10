"""Read v08 lights/cameras/extents so the Godot scene can be lit from real data."""
import bpy, json, math
from pathlib import Path

B = Path(__file__).resolve().parents[1]
P = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
SRC = P / 'outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC))
bpy.context.view_layer.update()

def godot_xyz(v):
    """Blender Z-up -> glTF/Godot Y-up."""
    return [v[0], v[2], -v[1]]

lights = []
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    d = o.data
    loc = o.matrix_world.translation
    # -Z is the emission direction in Blender; glTF keeps that convention.
    fwd = (o.matrix_world.to_3x3() @ __import__('mathutils').Vector((0, 0, -1))).normalized()
    lights.append({
        'name': o.name, 'type': d.type,
        'blender_location': list(loc), 'godot_position': godot_xyz(loc),
        'godot_direction': godot_xyz(fwd),
        'color': list(d.color), 'energy': d.energy,
        'size': getattr(d, 'size', None), 'size_y': getattr(d, 'size_y', None),
        'shape': getattr(d, 'shape', None),
        'spot_size_deg': math.degrees(getattr(d, 'spot_size', 0.0)) if d.type == 'SPOT' else None,
        'spot_blend': getattr(d, 'spot_blend', None) if d.type == 'SPOT' else None,
        'visible': not o.hide_render,
    })

cameras = []
for o in bpy.data.objects:
    if o.type != 'CAMERA':
        continue
    loc = o.matrix_world.translation
    fwd = (o.matrix_world.to_3x3() @ __import__('mathutils').Vector((0, 0, -1))).normalized()
    cameras.append({
        'name': o.name, 'blender_location': list(loc),
        'godot_position': godot_xyz(loc), 'godot_direction': godot_xyz(fwd),
        'lens_mm': o.data.lens, 'sensor_mm': o.data.sensor_width,
        'fov_y_deg': math.degrees(2 * math.atan(o.data.sensor_width / 2 / o.data.lens)),
    })

lo = [1e9] * 3; hi = [-1e9] * 3
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    for c in o.bound_box:
        w = o.matrix_world @ __import__('mathutils').Vector(c)
        for k in range(3):
            lo[k] = min(lo[k], w[k]); hi[k] = max(hi[k], w[k])

world = bpy.context.scene.world
wnodes = []
if world and world.use_nodes:
    for n in world.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeBackground':
            wnodes.append({'color': list(n.inputs['Color'].default_value),
                           'strength': n.inputs['Strength'].default_value})

out = {'source_blend': str(SRC), 'lights': lights, 'cameras': cameras,
       'blender_extents': {'min': lo, 'max': hi},
       'godot_extents': {'min': godot_xyz([lo[0], hi[1], lo[2]]), 'max': godot_xyz([hi[0], lo[1], hi[2]])},
       'world_background': wnodes,
       'view_transform': bpy.context.scene.view_settings.view_transform,
       'film_exposure': bpy.context.scene.view_settings.exposure}
(B / 'data/source_lighting.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
print('LIGHTS', len(lights), 'CAMERAS', len(cameras))
print('BLENDER_EXTENTS', [round(x,2) for x in lo], [round(x,2) for x in hi])
print('VIEW_TRANSFORM', out['view_transform'], 'EXPOSURE', out['film_exposure'])
for l in lights:
    print(' ', l['name'], l['type'], 'E=%.1f' % l['energy'], 'col', [round(c,2) for c in l['color']],
          'pos', [round(x,2) for x in l['godot_position']], 'vis', l['visible'])
