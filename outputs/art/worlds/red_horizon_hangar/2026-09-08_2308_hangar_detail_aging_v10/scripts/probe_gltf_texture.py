"""Probe: does Blender's glTF exporter keep baseColorFactor when Base Color is
Mix(MULTIPLY, image, color)?  If yes we can share a handful of grime textures
across all 39 materials instead of baking one texture per material."""
import bpy, json, struct, sys
from pathlib import Path
import numpy as np

OUT = Path(sys.argv[sys.argv.index('--out') + 1])
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

# a tileable grey grime image
S = 64
img = bpy.data.images.new('probe_grime', S, S)
px = np.ones((S, S, 4), dtype=np.float32)
px[..., :3] = np.random.default_rng(0).random((S, S, 1)) * 0.4 + 0.6
img.pixels.foreach_set(px.ravel())
img.filepath_raw = str(OUT / 'probe_grime.png')
img.file_format = 'PNG'
img.save()

def make_mat(name, color, mode):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pr = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(pr.outputs['BSDF'], out.inputs['Surface'])
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    if mode == 'mix':
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(tex.outputs['Color'], mix.inputs[6])   # A
        mix.inputs[7].default_value = (*color, 1.0)          # B
        nt.links.new(mix.outputs[2], pr.inputs['Base Color'])
    elif mode == 'mixrgb':
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 1.0
        nt.links.new(tex.outputs['Color'], mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*color, 1.0)
        nt.links.new(mix.outputs['Color'], pr.inputs['Base Color'])
    else:
        nt.links.new(tex.outputs['Color'], pr.inputs['Base Color'])
    # roughness from same image, via separate-color green  (glTF ORM pattern)
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(tex.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], pr.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], pr.inputs['Metallic'])
    return m

for i, (mode, col) in enumerate([('mix', (0.8, 0.2, 0.1)),
                                 ('mixrgb', (0.1, 0.6, 0.3)),
                                 ('plain', (1.0, 1.0, 1.0))]):
    bpy.ops.mesh.primitive_cube_add(location=(i * 3, 0, 0))
    ob = bpy.context.object
    ob.name = f'probe_{mode}'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.cube_project(); bpy.ops.object.mode_set(mode='OBJECT')
    ob.data.materials.append(make_mat(f'probe_{mode}', col, mode))

glb = OUT / 'probe.glb'
bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', export_apply=True)

data = glb.read_bytes()
assert data[:4] == b'glTF'
off = 12
chunk_len, chunk_type = struct.unpack_from('<II', data, off)
j = json.loads(data[off + 8: off + 8 + chunk_len].decode('utf-8'))
print('=== PROBE RESULT ===')
for m in j['materials']:
    pbr = m.get('pbrMetallicRoughness', {})
    print(json.dumps({'name': m['name'],
                      'baseColorFactor': pbr.get('baseColorFactor'),
                      'baseColorTexture': pbr.get('baseColorTexture'),
                      'metallicFactor': pbr.get('metallicFactor'),
                      'roughnessFactor': pbr.get('roughnessFactor'),
                      'mrTexture': pbr.get('metallicRoughnessTexture')}))
print('images=', len(j.get('images', [])), 'textures=', len(j.get('textures', [])))
