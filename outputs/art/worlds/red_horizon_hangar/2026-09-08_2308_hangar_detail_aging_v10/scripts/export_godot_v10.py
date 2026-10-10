"""Export the v10 hangar to a Godot-ready GLB.

Unlike the v02 export this one does NOT flatten materials: the v10 pass already
built every material in the exact node shape glTF understands, so the textures,
UVs and vertex-colour dust travel to Godot intact.  Lights and cameras still ride
out as JSON because glTF drops Blender's area lights.
"""
import bpy, json, math, struct, sys
from pathlib import Path
from mathutils import Vector, Matrix

ARGV = sys.argv[sys.argv.index('--') + 1:]
def arg(n, d=None): return ARGV[ARGV.index(n) + 1] if n in ARGV else d

BATCH = Path(arg('--batch'))
GLB = Path(arg('--glb'))
BL2GD = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))    # Blender Z-up -> Godot Y-up


def gd_transform(obj):
    m = obj.matrix_world
    return {'basis': [list((BL2GD @ m.to_3x3())[r]) for r in range(3)],
            'origin': list(BL2GD @ m.translation)}


def principled(mat):
    if not (mat.use_nodes and mat.node_tree):
        return None
    return next((n for n in mat.node_tree.nodes
                 if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)


# The glTF exporter ignores hide_render, so v08's Review_Guides curves - the
# walking-route annotations - were being baked into the game scene as glowing
# white ribbons on the floor, and into the collision mesh as invisible kerbs.
# Cycles never showed them, which is why they survived this long.
# Only geometry is dropped: the 66 hidden CTRL_* empties are the animation rig
# and cost nothing as glTF nodes, so they stay for future animation work.
GEOM = {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}
dropped = []
for o in list(bpy.data.objects):
    if o.hide_render and o.type in GEOM:
        dropped.append({'name': o.name, 'type': o.type})
        bpy.data.objects.remove(o, do_unlink=True)
print('DROPPED_HIDDEN %d %s' % (len(dropped), [d['name'] for d in dropped[:8]]))

bpy.context.view_layer.update()

mats = []
for m in bpy.data.materials:
    pr = principled(m)
    if pr is None:
        continue
    bc = pr.inputs['Base Color']
    factor = None
    if bc.is_linked:
        n = bc.links[0].from_node
        if n.bl_idname == 'ShaderNodeMix':
            factor = [round(float(v), 5) for v in n.inputs[7].default_value]
    else:
        factor = [round(float(v), 5) for v in bc.default_value]
    mats.append({'name': m.name, 'class': m.get('v10_class', 'none'),
                 'tile': round(float(m.get('v10_tile', 0.0)), 3),
                 'base_color': factor,
                 'emission': round(float(pr.inputs['Emission Strength'].default_value), 3)})

lights = []
for o in bpy.data.objects:
    if o.type != 'LIGHT' or o.hide_render:
        continue
    d = o.data
    down = -(BL2GD @ (o.matrix_world.to_3x3() @ Vector((0, 0, 1)))).normalized()
    lights.append({'name': o.name, 'blender_type': d.type, 'transform': gd_transform(o),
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
res = bpy.ops.export_scene.gltf(
    filepath=str(GLB), export_format='GLB', export_apply=True,
    export_cameras=False, export_lights=False,
    export_texcoords=True, export_normals=True,
    export_vertex_color='MATERIAL', export_all_vertex_colors=False,
    export_active_vertex_color_when_no_material=False,
    export_image_format='AUTO', export_materials='EXPORT',
    export_shared_accessors=True, export_unused_images=False,
    export_unused_textures=False)
if 'FINISHED' not in res:
    raise RuntimeError(f'glTF export failed: {res}')

# build_godot_scene.py also wants the world shader's background stack, so emit the
# same source_lighting.json shape from this scene rather than borrowing v02's.
wb = []
w = bpy.context.scene.world
if w and w.node_tree:
    for n in w.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeBackground':
            wb.append({'color': [float(v) for v in n.inputs['Color'].default_value],
                       'strength': float(n.inputs['Strength'].default_value)})

vs = bpy.context.scene.view_settings
(BATCH / 'data').mkdir(parents=True, exist_ok=True)
(BATCH / 'data/source_lighting.json').write_text(json.dumps(
    {'source_blend': bpy.data.filepath, 'world_background': wb,
     'view_transform': vs.view_transform, 'film_exposure': vs.exposure}, indent=2))
(BATCH / 'data/godot_scene_source.json').write_text(json.dumps(
    {'source_blend': bpy.data.filepath, 'output_glb': str(GLB),
     'blender_view_transform': vs.view_transform, 'blender_exposure': vs.exposure,
     'materials': mats, 'lights': lights, 'cameras': cams}, indent=2, ensure_ascii=False))

# ---- verify what actually landed in the container ------------------------
d = GLB.read_bytes()
cl, ct = struct.unpack_from('<II', d, 12)
j = json.loads(d[20:20 + cl].decode('utf-8'))
attrs = set()
prims = 0
for mesh in j['meshes']:
    for p in mesh['primitives']:
        attrs |= set(p['attributes'].keys())
        prims += 1
with_tex = sum(1 for m in j.get('materials', [])
               if 'baseColorTexture' in m.get('pbrMetallicRoughness', {}))
with_mr = sum(1 for m in j.get('materials', [])
              if 'metallicRoughnessTexture' in m.get('pbrMetallicRoughness', {}))
with_nrm = sum(1 for m in j.get('materials', []) if 'normalTexture' in m)
verify = {'bytes': len(d), 'dropped_hidden': dropped, 'meshes': len(j['meshes']), 'primitives': prims,
          'materials': len(j.get('materials', [])), 'images': len(j.get('images', [])),
          'attributes': sorted(attrs), 'materials_with_basecolor_texture': with_tex,
          'materials_with_mr_texture': with_mr, 'materials_with_normal_texture': with_nrm,
          'nodes': len(j.get('nodes', []))}
(BATCH / 'data/glb_verify.json').write_text(json.dumps(verify, indent=2))
print('EXPORT_OK ' + json.dumps(verify))
