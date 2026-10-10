"""Probe 2: roughness/metallic scalar factors alongside an MR texture, normal map,
and per-face-corner vertex colours."""
import bpy, json, struct, sys
from pathlib import Path
import numpy as np

OUT = Path(sys.argv[sys.argv.index('--out') + 1]); OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mkimg(name, fill, colorspace='sRGB'):
    S = 32
    im = bpy.data.images.new(name, S, S)
    px = np.ones((S, S, 4), dtype=np.float32); px[..., :3] = fill
    im.pixels.foreach_set(px.ravel())
    im.colorspace_settings.name = colorspace
    im.filepath_raw = str(OUT / f'{name}.png'); im.file_format = 'PNG'; im.save()
    return im

alb = mkimg('p2_alb', 0.7)
orm = mkimg('p2_orm', (0.0, 0.6, 0.0), 'Non-Color')
nrm = mkimg('p2_nrm', (0.5, 0.5, 1.0), 'Non-Color')

def build(name, color, rough_mul, metal_mul, use_vcol):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pr = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(pr.outputs['BSDF'], out.inputs['Surface'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = alb
    src = t.outputs['Color']
    if use_vcol:
        ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'dust'
        mv = nt.nodes.new('ShaderNodeMix'); mv.data_type = 'RGBA'; mv.blend_type = 'MULTIPLY'
        mv.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mv.inputs[6]); nt.links.new(ca.outputs['Color'], mv.inputs[7])
        src = mv.outputs[2]
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    nt.links.new(src, mix.inputs[6]); mix.inputs[7].default_value = (*color, 1.0)
    nt.links.new(mix.outputs[2], pr.inputs['Base Color'])

    to = nt.nodes.new('ShaderNodeTexImage'); to.image = orm
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_mul
    nt.links.new(sep.outputs['Green'], mr.inputs[0]); nt.links.new(mr.outputs[0], pr.inputs['Roughness'])
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = metal_mul
    nt.links.new(sep.outputs['Blue'], mm.inputs[0]); nt.links.new(mm.outputs[0], pr.inputs['Metallic'])

    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nrm
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.7
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], pr.inputs['Normal'])
    return m

for i, (nm_, col, rm, mm_, vc) in enumerate([('A', (0.8, 0.3, 0.2), 0.9, 0.15, True),
                                             ('B', (0.2, 0.5, 0.9), 0.4, 1.0, False)]):
    bpy.ops.mesh.primitive_cube_add(location=(i * 3, 0, 0))
    ob = bpy.context.object; ob.name = 'p2_' + nm_
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.cube_project(); bpy.ops.object.mode_set(mode='OBJECT')
    me = ob.data
    ca = me.color_attributes.new('dust', 'BYTE_COLOR', 'CORNER')
    n = len(me.loops)
    vals = np.tile(np.array([0.9, 0.8, 0.7, 1.0], dtype=np.float32), n)
    ca.data.foreach_set('color_srgb', vals)
    me.materials.append(build('p2_mat_' + nm_, col, rm, mm_, vc))

glb = OUT / 'probe2.glb'
bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', export_apply=True)
d = glb.read_bytes(); cl, ct = struct.unpack_from('<II', d, 12)
j = json.loads(d[20:20 + cl].decode())
print('=== PROBE2 ===')
for m in j['materials']:
    print(json.dumps({k: v for k, v in m.items() if k != 'extensions'}, sort_keys=True))
print('images=', len(j.get('images', [])), [im.get('name') for im in j.get('images', [])])
for mesh in j['meshes']:
    for p in mesh['primitives']:
        print('prim attrs:', sorted(p['attributes'].keys()))
