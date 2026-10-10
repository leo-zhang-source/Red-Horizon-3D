"""Studio contact sheet of every builder in proplib, so shapes get judged by eye
before they are scattered through a 260 m scene."""
import sys, math
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import proplib as P

OUT = Path(sys.argv[sys.argv.index('--out') + 1])
GROUP = sys.argv[sys.argv.index('--group') + 1] if '--group' in sys.argv else 'tools'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PALETTE = {
    P.STEEL: (0.42, 0.43, 0.45, 1), P.DARK: (0.10, 0.10, 0.12, 1),
    P.GRIP: (0.05, 0.05, 0.06, 1), P.RED: (0.42, 0.09, 0.06, 1),
    P.BLUE: (0.07, 0.15, 0.30, 1), P.WOOD: (0.28, 0.16, 0.07, 1),
    P.BRASS: (0.44, 0.32, 0.11, 1), 'Tool | canvas glove': (0.34, 0.28, 0.18, 1),
    'Tool | oily rag': (0.20, 0.19, 0.16, 1), 'Tool | olive drab': (0.14, 0.16, 0.10, 1),
    'Tool | rubber hose': (0.045, 0.045, 0.05, 1),
    'Light | service sodium': (1.0, 0.72, 0.35, 1),
    'Markings | aged ivory': (0.55, 0.52, 0.44, 1),
    'Metal | exposed edges': (0.34, 0.35, 0.36, 1),
    'Metal | aged graphite': (0.13, 0.13, 0.14, 1),
    'Armor | oxidised oxblood': (0.24, 0.07, 0.05, 1),
    'Aircraft | load-bearing gunmetal': (0.18, 0.19, 0.20, 1),
    'Mars | iron oxide dust': (0.32, 0.16, 0.09, 1),
    'Mars | basalt outcrop': (0.11, 0.10, 0.10, 1),
    'Damage | localized fracture rust': (0.26, 0.11, 0.05, 1),
    'Damage | rusted copper': (0.30, 0.14, 0.07, 1),
    'Mechanisms | carbon black': (0.04, 0.04, 0.045, 1),
    'Floor | dried hydraulic oil': (0.06, 0.055, 0.05, 1),
}


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    pr = m.node_tree.nodes['Principled BSDF']
    col = PALETTE.get(name, (0.5, 0.5, 0.5, 1))
    pr.inputs['Base Color'].default_value = col
    low = name.lower()
    pr.inputs['Metallic'].default_value = 0.85 if ('steel' in low or 'brass' in low or 'metal' in low) else 0.0
    pr.inputs['Roughness'].default_value = 0.42 if 'steel' in low else 0.72
    if 'sodium' in low:
        pr.inputs['Emission Color'].default_value = col
        pr.inputs['Emission Strength'].default_value = 6.0
    return m


GROUPS = {
    'tools': P.PEGBOARD_TOOLS,
    'bench': [('Vise', P.bench_vise), ('ToolboxOpen', P.toolbox), ('OilCan', P.oil_can),
              ('Rag', P.rag), ('FastenerTin', P.fastener_tin), ('LooseBolts', P.loose_bolts),
              ('WorkLamp', P.work_lamp), ('Clipboard', P.clipboard), ('Bracket', P.bracket_part),
              ('ToolCart', P.tool_cart)],
    'rack': [('JerryCan', P.jerry_can), ('LubeDrum', P.lube_drum), ('Bucket', P.bucket),
             ('HoseCoil', P.hose_coil), ('Filter', P.filter_cartridge), ('PanelStack', P.panel_stack),
             ('CableSpool', P.cable_spool), ('PartTray', P.part_tray), ('CrateWood', P.crate_wood),
             ('GearPinRack', P.gear_pin_rack)],
    'aging': [('DustDrift', lambda: P.dust_drift(2.4, 0.8, 0.16, 1)),
              ('DebrisChunk', lambda: P.debris_chunk(0.16, 3)),
              ('BrokenPanel', lambda: P.broken_panel(0.9, 0.6, 5)),
              ('Cable', lambda: P.dropped_cable((-0.9, 0, 0.9), (0.9, 0, 0.9), 0.55)),
              ('Puddle', lambda: P.puddle(0.8, 7)), ('TippedBarrel', P.tipped_barrel)],
}

items = GROUPS[GROUP]
cols = 5

# Two passes: build and measure first, then choose a cell pitch from the widest
# item so the sheet frames every prop at true relative scale without gaps.
built = []
for name, fn in items:
    part = fn()
    ob = part.to_object('PV_' + name)
    for mn in ob['v10_mats']:
        ob.data.materials.append(mat(mn))
    sc.collection.objects.link(ob)
    bpy.context.view_layer.update()
    bb = [Vector(c) for c in ob.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    built.append((ob, lo, hi))

pitch = max(max(hi.x - lo.x, hi.z - lo.z) for _, lo, hi in built) * 1.20
rows = (len(built) + cols - 1) // cols
top = 0.0
for i, (ob, lo, hi) in enumerate(built):
    cx = (i % cols) * pitch
    cy = -(i // cols) * pitch
    ob.location = (cx - (lo.x + hi.x) / 2, cy - (lo.y + hi.y) / 2, -lo.z)
    top = max(top, hi.z - lo.z)

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat('__ground'))
bpy.data.materials['__ground'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.19, 0.18, 1)

cx = (cols - 1) * pitch / 2
cy = -(rows - 1) * pitch / 2
w = cols * pitch
h = rows * pitch
cam_data = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cam_data)
sc.collection.objects.link(cam); sc.camera = cam
cam_data.type = 'ORTHO'
cam_data.ortho_scale = max(w, h) * 1.02
# Near-elevation view: enough tilt to read depth, flat enough to read silhouettes.
cam.location = (cx, cy - h * 1.1, max(w, h) * 0.62)
cam.rotation_euler = (Vector((cx, cy, top * 0.35)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

for loc, e in (((w, -h * 2, w), 3.0), ((-w, -h, w * 0.6), 1.4), ((cx, h, w * 0.5), 0.9)):
    ld = bpy.data.lights.new('L', 'SUN'); ld.energy = e; ld.angle = 0.35
    lo_ = bpy.data.objects.new('L', ld); lo_.location = loc
    lo_.rotation_euler = (Vector((cx, cy, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(lo_)
sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.10, 0.11, 0.13, 1)

sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 48
sc.render.resolution_x = 1600
sc.render.resolution_y = int(1600 * (rows * pitch) / (cols * pitch))
sc.render.filepath = str(OUT)
sc.view_settings.view_transform = 'AgX'
bpy.ops.render.render(write_still=True)
tris = sum(len(o.data.loop_triangles) for o in bpy.data.objects
           if o.type == 'MESH' and o.name.startswith('PV_') and (o.data.calc_loop_triangles() or True))
print(f'PREVIEW_OK group={GROUP} items={len(items)} tris={tris} pitch={pitch:.2f}m -> {OUT}')
