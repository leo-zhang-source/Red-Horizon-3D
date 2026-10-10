"""v10: shop detail + weathering pass over the v08 hangar.

Run inside Blender:
    blender -b <v08.blend> --python build_v10.py -- --out <v10.blend> [--stage props|age|all]

Design rules this pass sticks to:
  * Additive only.  No existing mesh's vertices are moved, so the hangar the
    collision bake and the Godot scene were built against stays valid.
  * New geometry lives in Detail_* collections, so it can be isolated or dropped.
  * Placement is checked against a rasterised floor occupancy grid rather than
    hand-tuned coordinates, because the hangar is dense and eyeballed props end up
    inside crates.
"""
import sys, math, json, random, zlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Euler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import proplib as P

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


OUT = Path(arg('--out'))
BATCH = Path(arg('--batch', str(HERE.parent)))
STAGE = arg('--stage', 'all')
SEED = int(arg('--seed', '20260908'))
rng = random.Random(SEED)

REPORT = {'props': {}, 'aging': {}, 'materials': {}}

# ------------------------------------------------------------------ helpers

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def wbb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


TOOL_PALETTE = {
    P.STEEL: ((0.330, 0.340, 0.355), 0.85, 0.42),
    P.DARK: ((0.055, 0.058, 0.065), 0.80, 0.48),
    P.GRIP: ((0.032, 0.032, 0.036), 0.00, 0.78),
    P.RED: ((0.235, 0.048, 0.032), 0.05, 0.55),
    P.BLUE: ((0.035, 0.075, 0.150), 0.05, 0.55),
    P.WOOD: ((0.150, 0.082, 0.036), 0.00, 0.74),
    P.BRASS: ((0.290, 0.196, 0.070), 0.85, 0.44),
    'Tool | canvas glove': ((0.175, 0.140, 0.088), 0.0, 0.88),
    'Tool | oily rag': ((0.088, 0.082, 0.070), 0.0, 0.85),
    'Tool | olive drab': ((0.062, 0.072, 0.045), 0.05, 0.70),
    'Tool | rubber hose': ((0.022, 0.022, 0.025), 0.0, 0.82),
    # v08's 'dried hydraulic oil' sits at 0.033 albedo - against a 0.11 floor it
    # reads as a hole, not a stain.  Scattered spills use this instead.
    'Floor | old spill': ((0.062, 0.056, 0.050), 0.0, 0.86),
}


def ensure_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    col, met, rough = TOOL_PALETTE.get(name, ((0.4, 0.4, 0.4), 0.0, 0.7))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    pr = m.node_tree.nodes.get('Principled BSDF')
    pr.inputs['Base Color'].default_value = (*col, 1.0)
    pr.inputs['Metallic'].default_value = met
    pr.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*col, 1.0)
    return m


def place(part, name, target, loc, rot=(0, 0, 0), scale=1.0):
    ob = part.to_object(name, loc, rot, scale)
    for mn in ob['v10_mats']:
        ob.data.materials.append(ensure_mat(mn))
    del ob['v10_mats']
    target.objects.link(ob)
    return ob


def local_extent(part_fn):
    """Build once off-scene just to learn a prop's size, then throw it away."""
    import bmesh
    p = part_fn()
    co = [v.co for v in p.bm.verts]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    p.bm.free()
    return lo, hi


def pack_row(entries, x0, x1, gap=0.05, max_gap=0.11):
    """Lay tools along a rail at their true widths.

    Spare space is shared out but capped: spreading eleven tools evenly over 3.2 m
    leaves museum-case gaps, whereas a real board is packed and then has one empty
    stretch where things are missing."""
    widths = [hi.x - lo.x for _, (lo, hi) in entries]
    span = (x1 - x0) - sum(widths)
    step = min(span / max(len(entries), 1), max_gap)
    used = sum(widths) + step * len(entries)
    out, cur = [], x0 + (x1 - x0 - used) * 0.12 + step * 0.5
    for (key, (lo, hi)), w in zip(entries, widths):
        cx = cur + w / 2 - (lo.x + hi.x) / 2
        out.append((key, cx, lo, hi))
        cur += w + step
    return out


# ========================================================== stage: props
BENCH = {'x0': -11.75, 'x1': -8.25, 'board_y': 3.80, 'top_z': 1.12,
         'y0': 2.95, 'y1': 3.85}

ROW_A = ['Wrench_24', 'PipeWrench', 'Hacksaw', 'BallPeenHammer', 'PryBar',
         'Mallet', 'AdjustableSpanner', 'Wrench_19', 'TorqueWrench',
         'GreaseGun', 'Wrench_13']
ROW_B = ['ScrewdriverFlat', 'TinSnips', 'SocketRail', 'ScrewdriverCross',
         'HandDrill', 'CClamp', 'Calipers', 'WireCoil', 'Gloves']


def build_pegboard(target):
    """Replace the seven identical placeholder pegs with a real hung tool wall."""
    doomed = [o for o in bpy.data.objects
              if o.name.startswith(('ToolBench_HangingTool', 'ToolBench_ToolHead'))]
    for o in doomed:
        bpy.data.objects.remove(o, do_unlink=True)

    builders = dict(P.PEGBOARD_TOOLS)
    extents = {k: local_extent(builders[k]) for k in ROW_A + ROW_B}
    n = 0
    hangs = []                                   # (x0, x1, bottom_z) for row A
    for row, keys, z_top, x0, x1 in (('A', ROW_A, 2.14, BENCH['x0'] + 0.14, BENCH['x1'] - 0.14),
                                     ('B', ROW_B, 1.60, BENCH['x0'] + 0.20, BENCH['x1'] - 0.20)):
        packed = pack_row([(k, extents[k]) for k in keys], x0, x1, 0.05)
        for key, cx, lo, hi in packed:
            h = hi.z - lo.z
            z = z_top - h / 2 - (lo.z + hi.z) / 2 + (lo.z + hi.z) / 2   # centre so top == z_top
            z = z_top - (hi.z - (lo.z + hi.z) / 2) - 0.0
            if row == 'B':
                # never hang a small tool where a long one already occupies the space
                clash = [b for (ax0, ax1, b) in hangs
                         if ax1 > cx - 0.06 and ax0 < cx + 0.06 and b < z_top]
                if clash:
                    z = min(clash) - (hi.z - lo.z) / 2 - 0.05
                    z = max(z, 1.20 + (hi.z - lo.z) / 2)
            ob = place(builders[key](), f'ToolWall_{key}', target,
                       (cx, BENCH['board_y'] - 0.055, z),
                       (0, 0, rng.uniform(-0.05, 0.05)))
            if row == 'A':
                hangs.append((cx + lo.x, cx + hi.x, z + lo.z))
            n += 1
    REPORT['props']['pegboard_tools'] = n
    REPORT['props']['placeholders_removed'] = len(doomed)


def build_bench_top(target):
    z = BENCH['top_z']
    items = [
        ('Vise', P.bench_vise, (-11.34, 3.56, z), (0, 0, -0.25)),
        ('ToolboxOpen', P.toolbox, (-8.78, 3.44, z), (0, 0, 0.10)),
        ('OilCan', P.oil_can, (-10.42, 3.63, z), (0, 0, 0.6)),
        ('FastenerTin', P.fastener_tin, (-10.06, 3.66, z), (0, 0, 0)),
        ('Rag', P.rag, (-9.62, 3.22, z), (0, 0, 0.9)),
        ('LooseBolts', lambda: P.loose_bolts(9, 4), (-9.28, 3.58, z), (0, 0, 0.3)),
        ('WorkLamp', P.work_lamp, (-11.62, 3.72, z), (0, 0, -1.1)),
        ('Clipboard', P.clipboard, (-10.02, 3.16, z), (0, 0, 0.2)),
        ('Bracket', P.bracket_part, (-10.86, 3.30, z), (0, 0, -0.4)),
    ]
    for name, fn, loc, rot in items:
        place(fn(), f'BenchTop_{name}', target, loc, rot)
    # two tools left lying on the bench rather than hung back up
    place(P.combination_wrench(0.25, 0.033), 'BenchTop_LooseWrench', target,
          (-9.92, 3.50, z + 0.018), (math.pi / 2, 0, 1.15))
    place(P.screwdriver(0.22, False, P.BLUE), 'BenchTop_LooseScrewdriver', target,
          (-10.62, 3.30, z + 0.016), (math.pi / 2, 0, -0.55))
    REPORT['props']['bench_items'] = len(items) + 2


RACKS = [{'y': 22.20, 'y0': 21.30, 'y1': 23.10}, {'y': 26.70, 'y0': 25.80, 'y1': 27.60}]
SHELF_TOPS = [0.24, 1.56, 2.91]


def shelf_occupancy(rack, top_z):
    """x-intervals on this shelf already taken by v08's crates."""
    taken = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Storage_'):
            continue
        lo, hi = wbb(o)
        if lo.z < top_z - 0.10 or lo.z > top_z + 0.55:
            continue
        if hi.y < rack['y0'] or lo.y > rack['y1']:
            continue
        taken.append((lo.x - 0.06, hi.x + 0.06))
    taken.sort()
    merged = []
    for a, b in taken:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def free_slots(rack, top_z, x0=-15.72, x1=-10.28, min_w=0.5):
    gaps, cur = [], x0
    for a, b in shelf_occupancy(rack, top_z):
        if a - cur >= min_w:
            gaps.append((cur, a))
        cur = max(cur, b)
    if x1 - cur >= min_w:
        gaps.append((cur, x1))
    return gaps


RACK_STOCK = [
    ('HoseCoil', lambda: P.hose_coil(0.26, 4), 0.58, 0.0),
    ('LubeDrum', lambda: P.lube_drum(0.52, 0.18), 0.40, 0.0),
    ('JerryCanA', lambda: P.jerry_can(0.40), 0.38, 0.0),
    ('JerryCanB', lambda: P.jerry_can(0.40), 0.38, 0.0),
    ('CrateWood', lambda: P.crate_wood(0.62, 0.46, 0.38), 0.66, 0.0),
    ('PanelStack', lambda: P.panel_stack(5, 1.00, 0.56), 1.06, 0.0),
    ('PartTrayA', lambda: P.part_tray(0.44, 0.30), 0.48, 0.0),
    ('PartTrayB', lambda: P.part_tray(0.44, 0.30), 0.48, 0.0),
    ('CableSpool', lambda: P.cable_spool(0.22, 0.28), 0.50, 0.0),
    ('Bucket', lambda: P.bucket(0.26, 0.14), 0.32, 0.0),
    ('FilterRow', lambda: P.filter_cartridge(0.24, 0.070), 0.18, 0.0),
    ('GearPinRack', P.gear_pin_rack, 0.66, 0.0),
    ('ToolboxClosed', lambda: P.toolbox(False, 0.44, 0.22, 0.18), 0.48, 0.0),
    ('CrateWoodB', lambda: P.crate_wood(0.56, 0.42, 0.34), 0.60, 0.0),
    ('HoseCoilB', lambda: P.hose_coil(0.22, 3), 0.50, 0.0),
    ('BucketB', lambda: P.bucket(0.24, 0.13), 0.30, 0.0),
]


# v08 filled every shelf bay with the same ammo crate.  Clearing six of the
# seventeen is the smallest edit that turns the stores wall into something with
# a stock list instead of a repeat pattern.
CRATES_TO_CLEAR = ['Storage_Ammo_0_1_1', 'Storage_Ammo_0_15_2', 'Storage_Ammo_0_28_0',
                   'Storage_Ammo_1_1_0', 'Storage_Ammo_1_15_1', 'Storage_Ammo_1_28_2']


def clear_crate_bays():
    n = 0
    for prefix in CRATES_TO_CLEAR:
        for o in [o for o in bpy.data.objects if o.name.startswith(prefix + '_')]:
            bpy.data.objects.remove(o, do_unlink=True)
            n += 1
    REPORT['props']['crate_parts_removed'] = n
    REPORT['props']['crate_bays_cleared'] = len(CRATES_TO_CLEAR)


def build_racks(target):
    clear_crate_bays()
    stock = list(RACK_STOCK)
    rng.shuffle(stock)
    placed = 0
    for rack in RACKS:
        for top in SHELF_TOPS:
            for gx0, gx1 in free_slots(rack, top):
                cur = gx0 + 0.10
                while stock and cur + stock[0][2] < gx1 - 0.08:
                    name, fn, w, _ = stock.pop(0)
                    cx = cur + w / 2
                    yoff = rng.uniform(-0.16, 0.16)
                    place(fn(), f'RackStock_{name}', target,
                          (cx, rack['y'] + yoff, top), (0, 0, rng.uniform(-0.30, 0.30)))
                    placed += 1
                    cur += w + rng.uniform(0.10, 0.26)
                    if name == 'FilterRow':      # cartridges come in a row
                        for k in range(3):
                            if cur + 0.18 > gx1 - 0.08:
                                break
                            place(P.filter_cartridge(0.24, 0.070),
                                  f'RackStock_FilterRow_{placed}_{k}', target,
                                  (cur + 0.09, rack['y'] + yoff + rng.uniform(-0.06, 0.06), top),
                                  (0, 0, rng.uniform(0, 3.0)))
                            placed += 1
                            cur += 0.19
    REPORT['props']['rack_stock'] = placed


def build_carts(target):
    spots = [((-9.55, -4.30, 0.0), (0, 0, 0.35)),
             ((-9.10, 1.55, 0.0), (0, 0, -1.45))]
    for i, (loc, rot) in enumerate(spots):
        place(P.tool_cart(0.74, 0.48, 0.88), f'ToolCart_{i:02d}', target, loc, rot)
        # a couple of things left on the cart top
        top = loc[2] + 0.94
        place(P.combination_wrench(0.28, 0.038), f'ToolCart_{i:02d}_Wrench', target,
              (loc[0] + 0.10, loc[1] - 0.02, top), (math.pi / 2, 0, rng.uniform(0, 3.1)))
        place(P.rag(), f'ToolCart_{i:02d}_Rag', target,
              (loc[0] - 0.18, loc[1] + 0.06, top - 0.01), (0, 0, rng.uniform(0, 3.1)))
    place(P.fastener_tin(0.10, 0.05), 'ToolCart_00_Tin', target,
          (-9.30, -4.14, 0.94), (0, 0, 0))
    REPORT['props']['carts'] = len(spots)


# ========================================================== stage: aging props
HALL = {'x0': -17.9, 'x1': 17.9, 'y0': -29.9, 'y1': 29.9}
CELL = 0.5


class FloorGrid:
    """Coarse occupancy of everything standing on the slab, so scattered debris
    never lands inside a crate, a landing-gear wheel or the stair stringer."""

    def __init__(self, z_max=1.6):
        self.nx = int((HALL['x1'] - HALL['x0']) / CELL) + 1
        self.ny = int((HALL['y1'] - HALL['y0']) / CELL) + 1
        self.g = np.zeros((self.nx, self.ny), bool)
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            lo, hi = wbb(o)
            if lo.z > z_max or hi.z < 0.02:
                continue
            if hi.z - lo.z < 0.05 and hi.z < 0.12:      # painted lines, oil decals
                continue
            self.mark(lo.x - 0.25, lo.y - 0.25, hi.x + 0.25, hi.y + 0.25)

    def _idx(self, x, y):
        return (int(np.clip((x - HALL['x0']) / CELL, 0, self.nx - 1)),
                int(np.clip((y - HALL['y0']) / CELL, 0, self.ny - 1)))

    def mark(self, x0, y0, x1, y1):
        a, b = self._idx(x0, y0)
        c, d = self._idx(x1, y1)
        self.g[a:c + 1, b:d + 1] = True

    def free(self, x, y, r=0.4):
        a, b = self._idx(x - r, y - r)
        c, d = self._idx(x + r, y + r)
        return not self.g[a:c + 1, b:d + 1].any()

    def sample(self, tries, r, box=None, weight=None):
        box = box or HALL
        for _ in range(tries):
            x = rng.uniform(box['x0'], box['x1'])
            y = rng.uniform(box['y0'], box['y1'])
            if not self.free(x, y, r):
                continue
            if weight and rng.random() > weight(x, y):
                continue
            return x, y
        return None


DAMAGE_ZONE = {'x0': -17.0, 'x1': -8.0, 'y0': 14.0, 'y1': 24.5}


def build_aging_props(target):
    grid = FloorGrid()
    counts = {}

    # -- wind-blown fines banked against the walls and fanning in at the door --
    drifts = 0
    for x, y, rot, ln in ([(-17.55, y, 0.0, 3.4) for y in np.arange(-26, 29, 6.4)] +
                          [(17.55, y, math.pi, 3.4) for y in np.arange(-24, 29, 7.1)] +
                          [(x, 29.55, -math.pi / 2, 3.0) for x in np.arange(-14, 15, 6.8)]):
        place(P.dust_drift(ln * rng.uniform(0.8, 1.25), rng.uniform(0.7, 1.15),
                           rng.uniform(0.09, 0.20), rng.randint(0, 9999)),
              f'Aging_DustDrift_{drifts:02d}', target,
              (x, y, 0.004), (0, 0, rot + math.pi / 2))
        drifts += 1
    # the open door is the fines' way in: a fan of drifts pointing up the bay
    for i in range(7):
        x = rng.uniform(-7.5, 7.5)
        y = -29.2 + abs(x) * 0.25 + rng.uniform(0, 3.4)
        if not grid.free(x, y, 0.9):
            continue
        place(P.dust_drift(rng.uniform(2.0, 4.2), rng.uniform(0.6, 1.1),
                           rng.uniform(0.06, 0.15), rng.randint(0, 9999)),
              f'Aging_DoorDrift_{i:02d}', target, (x, y, 0.004),
              (0, 0, rng.uniform(-0.5, 0.5) + math.pi / 2))
        drifts += 1
    counts['dust_drifts'] = drifts

    # -- rubble, heaviest under the damaged north-west bay ------------------
    def rubble_weight(x, y):
        d = min(abs(x - HALL['x0']), abs(x - HALL['x1']),
                abs(y - HALL['y0']), abs(y - HALL['y1']))
        w = 0.20 + 0.55 * math.exp(-d / 3.5)                     # hugs the walls
        if DAMAGE_ZONE['x0'] < x < DAMAGE_ZONE['x1'] and DAMAGE_ZONE['y0'] < y < DAMAGE_ZONE['y1']:
            w += 0.75
        if abs(x) < 9 and -8 < y < 8:                            # swept working bay
            w *= 0.15
        if abs(x) < 7.5 and -29 < y < 9:                         # swept tow lane
            w *= 0.25
        return min(w, 1.0)

    n = 0
    rubble_mats = (['Mars | basalt outcrop'] * 5 + ['Metal | aged graphite'] * 3 +
                   ['Mars | iron oxide dust'] * 2 + ['Damage | localized fracture rust'])
    for i in range(120):
        s = grid.sample(28, 0.30, weight=rubble_weight)
        if not s:
            continue
        sz = rng.uniform(0.040, 0.15)
        place(P.debris_chunk(sz, rng.randint(0, 9999), rng.choice(rubble_mats)),
              f'Aging_Rubble_{n:03d}', target, (s[0], s[1], sz * 0.42),
              (rng.uniform(0, 3.1), rng.uniform(0, 3.1), rng.uniform(0, 3.1)))
        grid.mark(s[0] - 0.2, s[1] - 0.2, s[0] + 0.2, s[1] + 0.2)
        n += 1
    counts['rubble'] = n

    # -- sheet metal shaken off the damaged bay -----------------------------
    n = 0
    for i in range(9):
        s = grid.sample(30, 0.7, box=DAMAGE_ZONE if i < 6 else None, weight=rubble_weight)
        if not s:
            continue
        place(P.broken_panel(rng.uniform(0.55, 1.05), rng.uniform(0.40, 0.75),
                             rng.randint(0, 9999)),
              f'Aging_BrokenPanel_{n:02d}', target, (s[0], s[1], 0.006),
              (0, 0, rng.uniform(0, 3.1)))
        grid.mark(s[0] - 0.6, s[1] - 0.6, s[0] + 0.6, s[1] + 0.6)
        n += 1
    counts['broken_panels'] = n

    # -- dried fluid on the slab -------------------------------------------
    n = 0
    for i in range(5):
        s = grid.sample(30, 0.5,
                        box={'x0': -12, 'x1': 12, 'y0': -14, 'y1': 12} if i < 4 else None)
        if not s:
            continue
        # One genuinely dark drip under the aircraft bay, the rest only tinted.
        mat = 'Floor | dried hydraulic oil' if i == 0 else 'Floor | old spill'
        place(P.puddle(rng.uniform(0.26, 0.58), rng.randint(0, 9999), mat),
              f'Aging_Stain_{n:02d}', target, (s[0], s[1], 0.008),
              (0, 0, rng.uniform(0, 3.1)))
        n += 1
    counts['floor_stains'] = n

    # -- toppled drums -------------------------------------------------------
    n = 0
    for i in range(4):
        s = grid.sample(40, 0.8)
        if not s:
            continue
        tipped = rng.random() < 0.6
        place(P.tipped_barrel(0.84, 0.27), f'Aging_Barrel_{n:02d}', target,
              (s[0], s[1], 0.27 if tipped else 0.0),
              (math.pi / 2 if tipped else 0, 0, rng.uniform(0, 3.1)))
        grid.mark(s[0] - 0.6, s[1] - 0.6, s[0] + 0.6, s[1] + 0.6)
        n += 1
    counts['barrels'] = n

    # -- conduit torn loose from the trusses ---------------------------------
    n = 0
    for i in range(7):
        x = rng.choice([-1, 1]) * rng.uniform(5.0, 15.5)
        y = rng.uniform(-26, 27)
        z = rng.uniform(11.0, 13.2)
        span = rng.uniform(2.2, 5.5)
        place(P.dropped_cable((x, y, z), (x + rng.uniform(-1.2, 1.2), y + span, z - rng.uniform(0, 1.2)),
                              sag=rng.uniform(0.8, 2.6), r=rng.uniform(0.016, 0.030)),
              f'Aging_LooseConduit_{n:02d}', target, (0, 0, 0))
        n += 1
    counts['loose_conduit'] = n

    REPORT['aging'].update(counts)
    return grid


# ========================================================== stage: surfaces
# Every material is routed to one of the eight generated surface classes.  `tile`
# is metres per texture repeat - it is baked into the UVs rather than a Mapping
# node, because glTF/Godot only reliably carry the UVs themselves.
CLASS_RULES = [
    # (match, class, tile, aging strength)
    # v08 hand-placed 13 damage decals on the airframe.  They are matched ahead of
    # the generic Damage rules so the aircraft keeps a hint of oxidation without
    # the full rusted-plate treatment the hangar gets.
    ('damage | rusted copper — aircraft',          'paintedmetal_clean', 0.9, 0.45),
    ('damage | localized fracture rust — aircraft', 'paintedmetal_clean', 0.9, 0.45),
    ('floor | old spill',             'concrete',     2.5, 1.00),
    ('floor | stained concrete',      'concrete',     6.5, 1.00),
    ('floor | dried hydraulic oil',   'concrete',     2.0, 1.00),
    ('markings | safety ochre floor', 'concrete',     3.0, 1.00),
    ('markings | aged ivory',         'concrete',     2.8, 1.00),
    ('markings | faded safety ochre', 'paintedmetal', 0.7, 1.00),
    ('paint | safety ochre metal',    'paintedmetal', 3.4, 1.00),
    ('wall | dusty grey alloy',       'wallpanel',    8.0, 1.00),
    ('door | oxidised oxblood',       'paintedmetal', 4.5, 1.00),
    ('armor | oxidised oxblood',      'paintedmetal', 3.2, 1.00),
    ('damage | localized fracture',   'rustymetal',   2.0, 1.00),
    ('damage | rusted copper',        'rustymetal',   2.2, 1.00),
    ('damage | light contact',        'baremetal',    3.0, 1.00),
    # This one lives on the airframe despite the Metal| prefix, so it has to be
    # matched before the generic hangar metal rule below.
    ('metal | exposed edges — v08 aircraft', 'baremetal_clean', 1.0, 0.40),
    ('metal | aged graphite',         'baremetal',    4.0, 1.00),
    ('metal | exposed edges',         'baremetal',    3.0, 1.00),
    ('mechanisms | carbon black',     'rubber',       1.6, 0.80),
    ('rubber | cracked tyre',         'rubber',       0.5, 1.00),
    ('mars |',                        'marsdust',     6.0, 0.40),
    ('glass |',                       'glassgrime',   1.5, 0.60),
    ('screen |',                      None,           0.0, 0.00),
    ('light |',                       None,           0.0, 0.00),
    ('aircraft | cockpit interior',   'rubber',       0.7, 0.55),
    ('aircraft | rubber seals',       'rubber',       0.5, 0.70),
    ('aircraft | main oxblood',       'paintedmetal_clean', 1.3, 0.40),
    ('aircraft | secondary burnt',    'paintedmetal_clean', 1.3, 0.40),
    ('aircraft | removable muted',    'paintedmetal_clean', 1.0, 0.45),
    ('aircraft |',                    'baremetal_clean',    1.0, 0.40),
    ('robot | enamel',                'paintedmetal_clean', 0.9, 0.45),
    ('robot |',                       'baremetal_clean',    0.8, 0.45),
    ('tool | rubber hose',            'rubber',       0.35, 0.9),
    ('tool | canvas glove',           'rubber',       0.25, 0.9),
    ('tool | oily rag',               'rubber',       0.25, 1.0),
    ('tool | hardwood',               'rubber',       0.30, 0.9),
    ('tool | black grip',             'rubber',       0.25, 0.8),
    ('tool | red enamel',             'paintedmetal', 0.45, 1.0),
    ('tool | blue enamel',            'paintedmetal', 0.45, 1.0),
    ('tool | olive drab',             'paintedmetal', 0.55, 1.0),
    ('tool |',                        'baremetal',    0.35, 1.0),
]


def classify(mat_name):
    low = mat_name.lower()
    for key, cls, tile, strength in CLASS_RULES:
        if low.startswith(key) or key in low:
            return cls, tile, strength
    return 'baremetal', 1.2, 0.9


# Aging of the flat colour itself.  A hangar mothballed under Mars dust loses
# chroma before it loses value, so saturation is cut harder than brightness.
AGE_RULES = [
    ('markings |', 0.84, 0.46, 0.26),        # (sat_mul, val_mul, warm_mix)
    ('paint | safety ochre', 0.88, 0.84, 0.10),
    ('door |', 0.92, 0.88, 0.08),
    ('armor |', 0.93, 0.90, 0.06),
    ('wall |', 0.93, 0.94, 0.11),
    ('floor | stained', 0.90, 0.94, 0.28),
    ('metal |', 0.95, 0.97, 0.07),
    ('mechanisms |', 0.97, 0.99, 0.03),
    ('damage |', 1.00, 0.99, 0.02),
    ('mars |', 1.00, 1.00, 0.00),
    ('glass |', 1.00, 0.97, 0.02),
    ('light |', 1.00, 1.00, 0.00),
    ('screen |', 1.00, 1.00, 0.00),
    ('aircraft | main oxblood', 0.98, 0.94, 0.02),
    ('aircraft | secondary burnt', 0.98, 0.94, 0.02),
    ('aircraft |', 0.97, 0.98, 0.02),
    ('robot |', 0.96, 0.97, 0.03),
    ('tool |', 0.96, 0.97, 0.03),
]
NORMAL_STRENGTH = {'concrete': 0.75, 'paintedmetal': 0.60, 'baremetal': 0.45,
                   'rustymetal': 0.95, 'wallpanel': 0.55, 'rubber': 0.55,
                   'marsdust': 0.85, 'glassgrime': 0.30}
DUSTCOL = Vector((0.42, 0.26, 0.15))         # Mars fines, linear
DUST_LUM = 0.2126 * DUSTCOL.x + 0.7152 * DUSTCOL.y + 0.0722 * DUSTCOL.z


def age_colour(name, col):
    """Fade a colour without bleaching it.

    The dust shift is renormalised to the colour's own luminance first.  Lerping
    straight at a fixed dust colour is what turned dark oxblood crates pink and
    made the floor come out *brighter* than the pristine v08: the raw dust value
    outweighs a dark base and drags every channel toward it, blue most of all.
    """
    sat, val, warm = 0.95, 0.96, 0.06
    low = name.lower()
    for key, s_, v_, w_ in AGE_RULES:
        if low.startswith(key):
            sat, val, warm = s_, v_, w_
            break
    c = Vector(col[:3])
    lum = 0.2126 * c.x + 0.7152 * c.y + 0.0722 * c.z
    c = Vector((lum, lum, lum)).lerp(c, sat) * val
    if lum > 1e-4 and warm > 0.0:
        lum2 = 0.2126 * c.x + 0.7152 * c.y + 0.0722 * c.z
        c = c.lerp(DUSTCOL * (lum2 / DUST_LUM), warm)      # hue only, same value
    return [min(max(v, 0.0), 1.0) for v in c]


def load_tex(path, non_color):
    key = path.name
    img = bpy.data.images.get(key)
    if img is None:
        img = bpy.data.images.load(str(path), check_existing=True)
        img.name = key
    img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    return img


def rewire_material(mat, texdir, stats):
    """Rebuild the material as: colour factor x grime texture x vertex dust,
    plus a packed rough/metal map and a normal map.  This is exactly the node
    shape the glTF exporter turns into baseColorFactor + baseColorTexture +
    metallicRoughnessTexture + normalTexture."""
    cls, tile, strength = classify(mat.name)
    base = list(mat.diffuse_color)[:3]
    metal, rough = float(mat.metallic), float(mat.roughness)
    emissive = None
    if mat.use_nodes and mat.node_tree:
        pr0 = next((n for n in mat.node_tree.nodes
                    if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
        if pr0:
            bi = pr0.inputs.get('Base Color')
            if bi is not None and not bi.is_linked:
                base = list(bi.default_value)[:3]
            elif bi is not None:
                ramp = _linked_ramp(bi)
                if ramp:
                    # v08 drives 18 of the 39 materials from a noise-fed colour ramp.
                    # The midpoint alone over-reads a ramp whose dark stop is wide,
                    # which is why the aircraft flattened out lighter than v08's
                    # procedural average.  Average the ramp instead.
                    n_s = 9
                    acc = [0.0, 0.0, 0.0]
                    for k in range(n_s):
                        c_ = ramp.evaluate((k + 0.5) / n_s)
                        for ci in range(3):
                            acc[ci] += c_[ci]
                    base = [v / n_s for v in acc]
            metal = float(pr0.inputs['Metallic'].default_value)
            rough = float(pr0.inputs['Roughness'].default_value)
            ei = pr0.inputs.get('Emission Strength')
            ec = pr0.inputs.get('Emission Color')
            if ei is not None and float(ei.default_value) > 0.001 and ec is not None:
                emissive = (list(ec.default_value)[:3], float(ei.default_value))

    aged = age_colour(mat.name, base)
    low = mat.name.lower()
    if low.startswith(('light |', 'screen |')) and 'dead' not in low and emissive is None:
        emissive = (list(base), 1.6)

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pr = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(pr.outputs['BSDF'], out.inputs['Surface'])

    entry = {'class': cls, 'tile': tile, 'base': [round(v, 4) for v in base],
             'aged': [round(v, 4) for v in aged]}

    if cls is None:
        pr.inputs['Base Color'].default_value = (*aged, 1.0)
        pr.inputs['Metallic'].default_value = metal
        pr.inputs['Roughness'].default_value = max(rough, 0.12)
    else:
        man = stats['manifest'][cls]
        alb = load_tex(texdir / f'{cls}_albedo.png', False)
        # No brightness compensation: the grime map's own mean (0.84-0.95) is
        # what makes the level read as dirtier, and a clean patch at texture 1.0
        # still lands on the material's full colour, so wear still reads bright.
        boosted = list(aged)
        entry['factor'] = [round(v, 4) for v in boosted]

        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = alb; tex.location = (-820, 260)
        vcol = nt.nodes.new('ShaderNodeVertexColor'); vcol.layer_name = 'dust'
        vcol.location = (-820, 40)
        m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'
        m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1.0
        m1.location = (-560, 180)
        nt.links.new(tex.outputs['Color'], m1.inputs[6])
        nt.links.new(vcol.outputs['Color'], m1.inputs[7])
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'
        m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1.0
        m2.location = (-330, 180)
        nt.links.new(m1.outputs[2], m2.inputs[6])
        m2.inputs[7].default_value = (*boosted, 1.0)
        nt.links.new(m2.outputs[2], pr.inputs['Base Color'])

        ormp = texdir / f'{cls}_orm.png'
        if ormp.exists():
            to = nt.nodes.new('ShaderNodeTexImage')
            to.image = load_tex(ormp, True); to.location = (-820, -220)
            sep = nt.nodes.new('ShaderNodeSeparateColor'); sep.location = (-560, -220)
            nt.links.new(to.outputs['Color'], sep.inputs['Color'])
            mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'
            mr.location = (-330, -160)
            # glTF multiplies roughnessFactor by the map's green channel, and a
            # factor above 1 is out of spec - Godot clamps it, which flattened
            # every concrete surface to fully rough.  Normalise by the map's own
            # mean so factor x map lands on the material's intended roughness.
            g_mean = max(float(man.get('orm_rough_mean', 0.62)), 0.05)
            mr.inputs[1].default_value = float(min(max(rough / g_mean, 0.05), 1.0))
            nt.links.new(sep.outputs['Green'], mr.inputs[0])
            nt.links.new(mr.outputs[0], pr.inputs['Roughness'])
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
            mm.location = (-330, -320)
            mm.inputs[1].default_value = float(min(max(metal, 0.04), 1.0)) if metal > 0.02 else 0.04
            nt.links.new(sep.outputs['Blue'], mm.inputs[0])
            nt.links.new(mm.outputs[0], pr.inputs['Metallic'])
        else:
            pr.inputs['Roughness'].default_value = max(rough, 0.12)
            pr.inputs['Metallic'].default_value = metal

        nrmp = texdir / f'{cls}_normal.png'
        if nrmp.exists():
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = load_tex(nrmp, True); tn.location = (-820, -560)
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-460, -560)
            nm.inputs['Strength'].default_value = round(
                NORMAL_STRENGTH.get(cls, 0.6) * (0.55 + 0.45 * strength), 3)
            nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], pr.inputs['Normal'])

    if 'dead' in low:
        emissive = None
    if emissive:
        col, st = emissive
        pr.inputs['Emission Color'].default_value = (*col, 1.0)
        pr.inputs['Emission Strength'].default_value = st
        entry['emission'] = [round(v, 4) for v in col] + [round(st, 3)]

    if 'glass' in low or 'canopy' in low:
        pr.inputs['Alpha'].default_value = 0.42
        entry['alpha'] = 0.42

    mat.diffuse_color = (*aged, 1.0)
    mat['v10_tile'] = tile
    mat['v10_class'] = cls or 'none'
    stats['materials'][mat.name] = entry
    return tile


def _linked_ramp(socket, seen=None):
    seen = seen if seen is not None else set()
    for link in socket.links:
        node = link.from_node
        if node.as_pointer() in seen:
            continue
        seen.add(node.as_pointer())
        if node.bl_idname == 'ShaderNodeValToRGB':
            return node.color_ramp
        for inp in node.inputs:
            if inp.is_linked:
                r = _linked_ramp(inp, seen)
                if r is not None:
                    return r
    return None


# ------------------------------------------------------- world-space UV + dust

def _hash_noise(p, freq, seed):
    """Cheap deterministic 3D value noise for large-scale grime variation."""
    q = p * freq
    i = np.floor(q)
    f = q - i
    f = f * f * (3.0 - 2.0 * f)
    acc = 0.0
    for ox in (0, 1):
        for oy in (0, 1):
            for oz in (0, 1):
                c = i + np.array([ox, oy, oz], np.float32)
                h = (c[:, 0] * 127.1 + c[:, 1] * 311.7 + c[:, 2] * 74.7 + seed * 13.3)
                v = np.modf(np.sin(h) * 43758.5453)[0]
                w = ((f[:, 0] if ox else 1 - f[:, 0]) *
                     (f[:, 1] if oy else 1 - f[:, 1]) *
                     (f[:, 2] if oz else 1 - f[:, 2]))
                acc = acc + v * w
    return acc


IN_SERVICE = ('aircraft', 'robot')          # flown/driven, so far less settled dust


def surface_pass(dust_scale=1.0):
    """One pass per mesh: box-project UVs in world space and bake a dust/dirt
    term into face-corner colours.

    The dust term is what stops 2400 flat-coloured boxes reading as a kit: it
    darkens undersides, warms every upward face, and dirties the bottom metre of
    every vertical surface, all from real world-space geometry."""
    stats = {'objects': 0, 'loops': 0, 'unshared': 0, 'skipped': 0}
    seen_meshes = {}
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH' or not ob.data.polygons:
            continue
        me = ob.data
        if me.users > 1:
            if id(me) in seen_meshes:
                me = me.copy()
                ob.data = me
                stats['unshared'] += 1
            else:
                seen_meshes[id(me)] = ob.name
        ds = dust_scale * (0.40 if ob.name.lower().startswith(IN_SERVICE) else 1.0)
        M = ob.matrix_world
        M3 = np.array(M.to_3x3(), np.float32)
        T = np.array(M.translation, np.float32)
        NM = np.array(M.to_3x3().inverted_safe().transposed(), np.float32)

        nv = len(me.vertices)
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co)
        wco = co.reshape(-1, 3) @ M3.T + T

        npoly = len(me.polygons)
        pn = np.empty(npoly * 3, np.float32); me.polygons.foreach_get('normal', pn)
        wn = pn.reshape(-1, 3) @ NM.T
        ln_ = np.linalg.norm(wn, axis=1, keepdims=True)
        wn = wn / np.maximum(ln_, 1e-8)
        ltot = np.empty(npoly, np.int32); me.polygons.foreach_get('loop_total', ltot)
        midx = np.empty(npoly, np.int32); me.polygons.foreach_get('material_index', midx)

        nl = len(me.loops)
        lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
        poly_of_loop = np.repeat(np.arange(npoly), ltot)

        p = wco[lv]                                  # world position per corner
        n = wn[poly_of_loop]                         # world face normal per corner

        # ---- tiles per corner, from each face's own material -------------
        tiles = np.full(nl, 1.2, np.float32)
        if me.materials:
            per_mat = np.array([max(float(m['v10_tile']), 0.05) if m and 'v10_tile' in m
                                else 1.2 for m in me.materials], np.float32)
            tiles = per_mat[np.clip(midx, 0, len(per_mat) - 1)][poly_of_loop]

        # ---- box projection ----------------------------------------------
        ax = np.argmax(np.abs(n), axis=1)
        u = np.where(ax == 0, p[:, 1], p[:, 0])
        v = np.where(ax == 2, p[:, 1], p[:, 2])
        # Every object that is not part of a continuous poured surface gets its
        # own UV phase.  Without this, a world-aligned projection repeats the same
        # patch in a perfect lattice down a 36 m wall and across 176 identical
        # columns, which reads as wallpaper no matter how subtle the texture is.
        # Floor slabs and painted floor markings are excluded: they abut edge to
        # edge, so a phase jump there would show as a seam.
        classes = {m.get('v10_class') for m in me.materials if m}
        continuous = 'concrete' in classes
        if not continuous:
            # Class tiles are sized to stop big architecture repeating, which
            # leaves a 1.5 m crate sampling half a tile of smooth nothing.  Cap
            # the tile to the object's own size so props still carry detail:
            # repetition cannot show on something smaller than one tile anyway.
            bb = ob.bound_box
            span = max(max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3))
            span *= max(abs(v) for v in ob.scale)
            tiles = np.minimum(tiles, max(span * 0.8, 0.25))
            # zlib.crc32, not hash(): Python salts str hashes per process, so the
            # built .blend would differ between runs with no source change.
            h = zlib.crc32(ob.name.encode('utf-8'))
            u = u + (h % 977) * 0.317
            v = v + (h // 977 % 977) * 0.413
        uv = np.empty((nl, 2), np.float32)
        uv[:, 0] = u / tiles
        uv[:, 1] = v / tiles

        lay = me.uv_layers.get('UVMap') or (me.uv_layers.new(name='UVMap')
                                            if len(me.uv_layers) == 0 else me.uv_layers[0])
        lay.data.foreach_set('uv', uv.ravel())

        # ---- dust / dirt into face-corner colour --------------------------
        up = np.clip(n[:, 2], 0.0, 1.0) ** 0.7
        down = np.clip(-n[:, 2], 0.0, 1.0)
        vertical = 1.0 - np.abs(n[:, 2])
        splash = np.clip(1.0 - p[:, 2] / 1.30, 0.0, 1.0) * vertical
        high = np.clip((p[:, 2] - 8.0) / 6.0, 0.0, 1.0)
        blotch = _hash_noise(p, 1.0 / 5.5, (zlib.crc32(ob.name.encode('utf-8')) % 997) * 0.01)

        tone = 1.0 - 0.07 * ds * (0.35 + 0.65 * blotch)
        tone = tone - 0.09 * down * ds                 # cavity / underside
        tone = tone - 0.10 * splash * ds               # kicked-up floor dirt
        tone = tone - 0.04 * high * ds                 # soot near the roof
        tone = np.clip(tone, 0.70, 1.0)

        warm = np.clip((0.22 * up + 0.14 * splash) * ds, 0.0, 0.45)
        col = np.empty((nl, 4), np.float32)
        dc = np.array([1.0, 0.865, 0.700], np.float32)          # dust multiplier
        col[:, 0] = tone * (1.0 - warm + warm * dc[0])
        col[:, 1] = tone * (1.0 - warm + warm * dc[1])
        col[:, 2] = tone * (1.0 - warm + warm * dc[2])
        col[:, 3] = 1.0

        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
        ca = me.color_attributes.new('dust', 'BYTE_COLOR', 'CORNER')
        ca.data.foreach_set('color', col.ravel())

        stats['objects'] += 1
        stats['loops'] += nl
    return stats


def soften_aircraft_damage():
    """Give the airframe its own copies of the two Damage materials.

    They are shared with the hangar's rubble, wall damage and door plating, where
    heavy rust is correct; the aircraft is in service and should not read the same.
    """
    n = 0
    made = {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not ob.name.startswith('Aircraft'):
            continue
        slots = [i for i, m in enumerate(ob.data.materials)
                 if m and m.name.lower().startswith('damage |')]
        if not slots:
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        for i in slots:
            src = ob.data.materials[i]
            key = src.name
            if key not in made:
                cp = src.copy()
                cp.name = f'{key} — aircraft'
                made[key] = cp
            ob.data.materials[i] = made[key]
            n += 1
    REPORT['aging']['aircraft_damage_slots_softened'] = n
    REPORT['aging']['aircraft_damage_materials'] = sorted(m.name for m in made.values())
    return n


def kill_some_lamps():
    """A reopened hangar does not get every fitting replaced.  Roughly a third of
    the overhead tubes stay dark."""
    dead = bpy.data.materials.get('Light | dead tube')
    if dead is None:
        dead = bpy.data.materials.new('Light | dead tube')
        dead.use_nodes = True
        pr = dead.node_tree.nodes.get('Principled BSDF')
        pr.inputs['Base Color'].default_value = (0.085, 0.088, 0.082, 1)
        pr.inputs['Roughness'].default_value = 0.55
        pr.inputs['Metallic'].default_value = 0.0
        dead.diffuse_color = (0.085, 0.088, 0.082, 1)
    n = 0
    r = random.Random(SEED + 7)
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not ob.name.startswith(('Lamp_WorkingDiffuser',
                                                        'Wall_EmergencyStrip')):
            continue
        slots = [i for i, m in enumerate(ob.data.materials)
                 if m and m.name.lower().startswith('light |')]
        if not slots or r.random() > 0.38:
            continue
        if ob.data.users > 1:            # linked duplicate: do not blank the whole row
            ob.data = ob.data.copy()
        for i in slots:
            ob.data.materials[i] = dead
        n += 1
    REPORT['aging']['dead_light_fixtures'] = n
    return n


# ================================================================== main

def tri_count():
    n = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def main():
    bpy.context.view_layer.update()
    REPORT['input_tris'] = tri_count()
    REPORT['input_objects'] = len([o for o in bpy.data.objects if o.type == 'MESH'])

    if STAGE in ('props', 'all'):
        detail = coll('Detail_v10')
        tools = coll('Detail_Tools', detail)
        clutter = coll('Detail_Clutter', detail)
        build_pegboard(tools)
        build_bench_top(tools)
        build_racks(clutter)
        build_carts(clutter)
        print('PROPS', json.dumps(REPORT['props']))

    if STAGE in ('age', 'all'):
        detail = coll('Detail_v10')
        aging = coll('Detail_Aging', detail)
        build_aging_props(aging)
        soften_aircraft_damage()
        kill_some_lamps()
        print('AGING', json.dumps(REPORT['aging']))

        texdir = BATCH / 'textures'
        manifest = json.loads((texdir / 'manifest.json').read_text())
        stats = {'manifest': manifest, 'materials': {}}
        for m in list(bpy.data.materials):
            if m.name.startswith('Dots Stroke'):
                continue
            rewire_material(m, texdir, stats)
        REPORT['materials'] = stats['materials']
        sp = surface_pass()
        REPORT['surface_pass'] = sp
        print('SURFACE', json.dumps(sp))

    bpy.context.view_layer.update()
    REPORT['output_tris'] = tri_count()
    REPORT['output_objects'] = len([o for o in bpy.data.objects if o.type == 'MESH'])
    REPORT['material_count'] = len(bpy.data.materials)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    (BATCH / 'data').mkdir(parents=True, exist_ok=True)
    (BATCH / 'data/v10_build_report.json').write_text(json.dumps(REPORT, indent=2))
    print(f"BUILD_OK objects {REPORT['input_objects']}->{REPORT['output_objects']} "
          f"tris {REPORT['input_tris']}->{REPORT['output_tris']} "
          f"mats={REPORT['material_count']} -> {OUT}")


main()
