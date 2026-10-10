"""Export v08 to a Godot-ready GLB.

Two things the v08 GLB got wrong and this fixes:
  1. Materials whose Base Color is driven by a Color Ramp exported as pure white.
     Bake the ramp midpoint into a flat Principled node before exporting.
  2. Lights/cameras are dropped from the GLB; their real transforms are written to
     JSON instead so main.tscn can rebuild them as native Godot nodes.
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

B = Path(__file__).resolve().parents[1]
P = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
SRC = P / 'outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend'
GLB = B / 'godot_project/assets/Red_Horizon_ARES07_Godot_v02.glb'

# Blender Z-up -> Godot Y-up, the same basis change glTF applies to the meshes.
BL2GD = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))


def linked_color_ramp(socket, visited=None):
    visited = visited if visited is not None else set()
    for link in socket.links:
        node = link.from_node
        if node.as_pointer() in visited:
            continue
        visited.add(node.as_pointer())
        if node.bl_idname == 'ShaderNodeValToRGB':
            return node.color_ramp
        for inp in node.inputs:
            if inp.is_linked:
                ramp = linked_color_ramp(inp, visited)
                if ramp is not None:
                    return ramp
    return None


def flatten(mat):
    base = tuple(mat.diffuse_color); metallic = float(mat.metallic)
    rough = float(mat.roughness); source = 'material_defaults'
    if mat.use_nodes and mat.node_tree:
        pr = next((n for n in mat.node_tree.nodes
                   if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
        if pr:
            bi = pr.inputs.get('Base Color')
            if bi:
                if bi.is_linked:
                    ramp = linked_color_ramp(bi)
                    if ramp:
                        base = tuple(ramp.evaluate(0.5)); source = 'color_ramp_midpoint'
                    else:
                        base = tuple(bi.default_value); source = 'principled_fallback'
                else:
                    base = tuple(bi.default_value); source = 'principled_default'
            if pr.inputs.get('Metallic'):
                metallic = float(pr.inputs['Metallic'].default_value)
            if pr.inputs.get('Roughness'):
                rough = float(pr.inputs['Roughness'].default_value)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes; nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    pr = nodes.new('ShaderNodeBsdfPrincipled')
    pr.inputs['Base Color'].default_value = base
    pr.inputs['Metallic'].default_value = max(0.0, min(metallic, 1.0))
    pr.inputs['Roughness'].default_value = max(0.12, min(rough, 1.0))
    low = mat.name.lower()
    glass = 'glass' in low or 'canopy' in low
    if glass:
        base = (0.035, 0.12, 0.18, 0.35)
        pr.inputs['Base Color'].default_value = base
        pr.inputs['Metallic'].default_value = 0.0
        pr.inputs['Roughness'].default_value = 0.12
        if pr.inputs.get('Alpha'):
            pr.inputs['Alpha'].default_value = 0.35
    # Emissive fixtures: the lamp housings should read as lit, not as grey plastic.
    emissive = None
    if low.startswith('light |') or low.startswith('screen |'):
        emissive = [c * 1.0 for c in base[:3]]
        pr.inputs['Emission Color'].default_value = (*base[:3], 1.0)
        pr.inputs['Emission Strength'].default_value = 1.6
    mat.node_tree.links.new(pr.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = base
    return {'name': mat.name, 'base_color': [round(float(v), 5) for v in base],
            'metallic': round(float(pr.inputs['Metallic'].default_value), 5),
            'roughness': round(float(pr.inputs['Roughness'].default_value), 5),
            'source': source, 'glass': glass, 'emission': emissive}


def gd_transform(obj):
    """Return a Godot Transform3D basis+origin for a Blender light/camera."""
    m = obj.matrix_world
    basis = BL2GD @ m.to_3x3()
    o = BL2GD @ m.translation
    return {'basis': [list(basis[r]) for r in range(3)], 'origin': list(o)}


bpy.ops.wm.open_mainfile(filepath=str(SRC))
bpy.context.view_layer.update()

mats = [flatten(m) for m in bpy.data.materials]

lights = []
for o in bpy.data.objects:
    if o.type != 'LIGHT' or o.hide_render:
        continue
    d = o.data
    t = gd_transform(o)
    down = -(BL2GD @ (o.matrix_world.to_3x3() @ Vector((0, 0, 1)))).normalized()
    lights.append({'name': o.name, 'blender_type': d.type, 'transform': t,
                   'aim': list(down), 'color': [round(c, 5) for c in d.color],
                   'watts': d.energy,
                   'size': round(float(getattr(d, 'size', 0.0)), 4),
                   'size_y': round(float(getattr(d, 'size_y', 0.0)), 4),
                   'shape': getattr(d, 'shape', None),
                   'spot_deg': math.degrees(d.spot_size) if d.type == 'SPOT' else None})

cams = []
for o in bpy.data.objects:
    if o.type != 'CAMERA':
        continue
    hfov = 2 * math.atan(o.data.sensor_width / 2 / o.data.lens)
    cams.append({'name': o.name, 'transform': gd_transform(o),
                 'h_fov_deg': math.degrees(hfov),
                 'v_fov_deg_at_1_6': math.degrees(2 * math.atan(math.tan(hfov / 2) / 1.6)),
                 'lens_mm': o.data.lens})

GLB.parent.mkdir(parents=True, exist_ok=True)
res = bpy.ops.export_scene.gltf(filepath=str(GLB), export_format='GLB',
                               export_cameras=False, export_lights=False,
                               export_apply=True)
if 'FINISHED' not in res:
    raise RuntimeError(f'glTF export failed: {res}')

vs = bpy.context.scene.view_settings
(B / 'data/godot_scene_source.json').write_text(json.dumps(
    {'source_blend': str(SRC), 'output_glb': str(GLB),
     'blender_view_transform': vs.view_transform, 'blender_exposure': vs.exposure,
     'materials': mats, 'lights': lights, 'cameras': cams}, indent=2, ensure_ascii=False))
print('EXPORT_OK materials=%d lights=%d cameras=%d' % (len(mats), len(lights), len(cams)))
