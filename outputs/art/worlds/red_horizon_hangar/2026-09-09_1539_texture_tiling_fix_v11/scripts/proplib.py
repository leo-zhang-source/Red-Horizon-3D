"""Parametric shop-tool and clutter builders for the v10 detail pass.

Each builder returns a `Part`: one bmesh with per-face material slots, so a whole
wrench arrives as a single object instead of nine boxes.  The hangar's existing
props are one-object-per-box, but at ~60 new tools that convention would add ~400
draw calls to Godot for no visual gain.

Local convention for anything that hangs on the pegboard: +Z is up the tool, +X is
its width, +Y is its thickness away from the board.  The placer only has to give a
position and a spin about Z.
"""
import math
import bmesh
from mathutils import Matrix, Vector, Euler

TAU = math.pi * 2


class Part:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    # -- material slots ----------------------------------------------------
    def slot(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _tag(self, faces, mi):
        for f in faces:
            f.material_index = mi

    def _new_faces(self, before):
        return [f for f in self.bm.faces if f.index == -1 or f not in before]

    # -- primitives --------------------------------------------------------
    def box(self, center, size, mat, rot=None, shear=None):
        mi = self.slot(mat)
        M = Matrix.Translation(Vector(center))
        if rot is not None:
            M = M @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        M = M @ Matrix.Diagonal(Vector((*size, 1.0)))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._tag([f for v in r['verts'] for f in v.link_faces], mi)
        return r

    def cyl(self, p0, p1, r0, mat, r1=None, segs=10, caps=True):
        """Cylinder/cone spanning two points; the workhorse for shafts and handles."""
        mi = self.slot(mat)
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        h = d.length
        if h < 1e-6:
            return None
        q = d.normalized().to_track_quat('Z', 'Y')
        M = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4() @ Matrix.Scale(1, 4)
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=segs,
                                    radius1=r0, radius2=(r0 if r1 is None else r1),
                                    depth=h, matrix=M)
        self._tag([f for v in res['verts'] for f in v.link_faces], mi)
        return res

    def sphere(self, center, r, mat, u=8, v=6):
        mi = self.slot(mat)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=r,
                                        matrix=Matrix.Translation(Vector(center)))
        self._tag([f for vv in res['verts'] for f in vv.link_faces], mi)
        return res

    def ring(self, center, r, tube, mat, segs=10, axis='Y', arc=1.0, start=0.0):
        """Closed or partial ring built from short cylinders - wrench eyes, coiled
        hose, clamp frames."""
        cx, cy, cz = center
        n = max(3, int(segs * arc))
        pts = []
        for i in range(n + 1):
            a = start + TAU * arc * i / n
            c, s = math.cos(a), math.sin(a)
            if axis == 'Y':
                pts.append((cx + r * c, cy, cz + r * s))
            elif axis == 'Z':
                pts.append((cx + r * c, cy + r * s, cz))
            else:
                pts.append((cx, cy + r * c, cz + r * s))
        for a, b in zip(pts, pts[1:]):
            self.cyl(a, b, tube, mat, segs=6)
        return pts

    def hex(self, center, r, h, mat, axis='Z'):
        p0 = list(center); p1 = list(center)
        i = 'XYZ'.index(axis)
        p0[i] -= h / 2; p1[i] += h / 2
        return self.cyl(p0, p1, r, mat, segs=6)

    # -- finish ------------------------------------------------------------
    def to_object(self, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, shade_smooth=False):
        import bpy
        me = bpy.data.meshes.new(name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        ob.location = loc
        ob.rotation_euler = rot
        ob.scale = (scale,) * 3
        ob['v10_mats'] = self.mats
        if shade_smooth:
            for p in me.polygons:
                p.use_smooth = True
        return ob


# ====================================================================== tools
# Sizes are real: a combination wrench is 0.24 m, a pry bar 0.75 m.  The pegboard
# placeholders they replace were all 0.53 m, which is part of why the wall read as
# a row of identical pegs.

STEEL = 'Tool | worn steel'
DARK = 'Tool | blued steel'
GRIP = 'Tool | black grip'
RED = 'Tool | red enamel'
BLUE = 'Tool | blue enamel'
WOOD = 'Tool | hardwood handle'
BRASS = 'Tool | brass fitting'


def combination_wrench(L=0.24, w=0.032):
    p = Part()
    sh = w * 0.36
    p.box((0, 0, 0), (w * 0.52, sh, L * 0.66), STEEL)
    # open end: two prongs with a gap
    top = L * 0.33
    jaw = w * 0.55
    for s in (-1, 1):
        p.box((s * jaw * 0.62, 0, top + L * 0.10), (jaw * 0.42, sh, L * 0.20), STEEL)
    p.box((0, 0, top + L * 0.02), (w * 0.95, sh, L * 0.055), STEEL)
    # box end
    p.ring((0, 0, -top - L * 0.10), w * 0.52, sh * 0.72, STEEL, segs=10)
    p.box((0, 0, -top + L * 0.02), (w * 0.62, sh, L * 0.07), STEEL)
    return p


def pipe_wrench(L=0.42):
    p = Part()
    p.box((0, 0, -L * 0.20), (0.030, 0.017, L * 0.62), RED)
    p.box((0, 0, L * 0.16), (0.026, 0.020, L * 0.22), STEEL)          # frame
    p.box((0.030, 0, L * 0.30), (0.075, 0.016, 0.016), STEEL)         # fixed jaw
    p.box((0.030, 0, L * 0.205), (0.070, 0.015, 0.014), STEEL)        # movable jaw
    p.cyl((0, -0.012, L * 0.255), (0, 0.012, L * 0.255), 0.017, DARK, segs=10)  # nut
    p.box((0, 0, -L * 0.50), (0.034, 0.019, 0.018), DARK)
    return p


def ball_peen_hammer(L=0.33):
    p = Part()
    p.cyl((0, 0, -L * 0.5), (0, 0, L * 0.30), 0.014, WOOD, r1=0.018, segs=8)
    p.cyl((-0.055, 0, L * 0.36), (0.038, 0, L * 0.36), 0.019, STEEL, segs=10)
    p.box((-0.075, 0, L * 0.36), (0.042, 0.030, 0.030), STEEL)        # face
    p.sphere((0.050, 0, L * 0.36), 0.017, STEEL)                       # peen
    p.cyl((0, 0, L * 0.30), (0, 0, L * 0.40), 0.020, DARK, segs=8)
    return p


def mallet(L=0.32):
    p = Part()
    p.cyl((0, 0, -L * 0.5), (0, 0, L * 0.26), 0.015, WOOD, segs=8)
    p.cyl((-0.055, 0, L * 0.34), (0.055, 0, L * 0.34), 0.036, GRIP, segs=10)
    return p


def pry_bar(L=0.75):
    p = Part()
    p.cyl((0, 0, -L * 0.5), (0, 0, L * 0.34), 0.011, DARK, r1=0.009, segs=8)
    # hooked claw: three short chords approximate the bend
    p.cyl((0, 0, L * 0.34), (0.020, 0, L * 0.44), 0.010, DARK, segs=8)
    p.cyl((0.020, 0, L * 0.44), (0.062, 0, L * 0.47), 0.009, DARK, segs=8)
    p.box((0.082, 0, L * 0.472), (0.030, 0.020, 0.007), DARK, rot=(0, 0.25, 0))
    p.box((0, 0, -L * 0.50), (0.026, 0.019, 0.010), DARK, rot=(0, 0.55, 0))
    return p


def adjustable_spanner(L=0.30):
    p = Part()
    p.box((0, 0, -L * 0.16), (0.026, 0.011, L * 0.66), STEEL)
    p.box((0, 0, L * 0.28), (0.052, 0.013, L * 0.10), STEEL)
    p.box((0.026, 0, L * 0.40), (0.052, 0.013, 0.013), STEEL)         # fixed jaw
    p.box((0.020, 0, L * 0.335), (0.044, 0.012, 0.012), DARK)         # sliding jaw
    p.cyl((0, -0.010, L * 0.245), (0, 0.010, L * 0.245), 0.013, DARK, segs=10)
    p.box((0, 0, -L * 0.49), (0.020, 0.010, 0.014), STEEL)
    return p


def tin_snips(L=0.28):
    p = Part()
    for s in (-1, 1):
        p.box((s * 0.014, 0, -L * 0.24), (0.010, 0.026, L * 0.46), RED, rot=(0, s * 0.05, 0))
        p.box((s * 0.007, 0, L * 0.20), (0.007, 0.016, L * 0.34), STEEL, rot=(0, -s * 0.04, 0))
    p.cyl((0, -0.016, L * 0.06), (0, 0.016, L * 0.06), 0.008, DARK, segs=8)
    return p


def hacksaw(L=0.42):
    p = Part()
    p.box((0, 0, L * 0.16), (L * 0.86, 0.012, 0.016), STEEL)          # spine
    p.box((-L * 0.42, 0, L * 0.03), (0.014, 0.012, 0.28), STEEL)      # front post
    p.box((L * 0.40, 0, L * 0.02), (0.014, 0.012, 0.24), STEEL)
    p.box((0, 0, -L * 0.12), (L * 0.82, 0.004, 0.028), DARK)          # blade
    p.cyl((L * 0.42, 0, -L * 0.02), (L * 0.42, 0, -L * 0.30), 0.017, GRIP, segs=8)
    return p


def screwdriver(L=0.24, flat=True, colour=RED):
    p = Part()
    p.cyl((0, 0, -L * 0.5), (0, 0, -L * 0.06), 0.014, colour, segs=8)
    for i in range(6):                                                 # flutes
        a = TAU * i / 6
        p.box((0.013 * math.cos(a), 0.013 * math.sin(a), -L * 0.28),
              (0.005, 0.005, L * 0.40), colour, rot=(0, 0, a))
    p.cyl((0, 0, -L * 0.06), (0, 0, L * 0.44), 0.0042, STEEL, segs=8)
    if flat:
        p.box((0, 0, L * 0.47), (0.011, 0.0022, 0.020), STEEL)
    else:
        p.cyl((0, 0, L * 0.44), (0, 0, L * 0.50), 0.0055, STEEL, r1=0.0008, segs=6)
    return p


def torque_wrench(L=0.50):
    p = Part()
    p.cyl((0, 0, -L * 0.5), (0, 0, -L * 0.18), 0.014, GRIP, segs=8)
    p.cyl((0, 0, -L * 0.18), (0, 0, L * 0.40), 0.011, STEEL, segs=8)
    p.box((0, 0, -L * 0.10), (0.024, 0.020, 0.055), DARK)              # scale window
    p.box((0, -0.011, -L * 0.10), (0.016, 0.003, 0.030), BRASS)
    p.cyl((0, -0.014, L * 0.44), (0, 0.014, L * 0.44), 0.023, STEEL, segs=12)
    p.box((0, 0, L * 0.44), (0.016, 0.016, 0.028), DARK)
    return p


def calipers(L=0.26):
    p = Part()
    p.box((0, 0, 0), (0.020, 0.006, L * 0.86), STEEL)
    p.box((-0.020, 0, L * 0.40), (0.022, 0.006, 0.010), STEEL)
    p.box((-0.026, 0, L * 0.33), (0.010, 0.006, 0.075), STEEL)         # fixed jaw
    p.box((-0.024, 0, L * 0.14), (0.014, 0.010, 0.070), DARK)          # slider jaw
    p.box((0.012, 0, L * 0.16), (0.020, 0.010, 0.036), DARK)
    return p


def c_clamp(size=0.13):
    p = Part()
    p.ring((0, 0, 0), size * 0.52, size * 0.075, DARK, segs=12, arc=0.72, start=0.55)
    p.cyl((0, 0, -size * 0.62), (0, 0, size * 0.16), size * 0.055, STEEL, segs=8)
    p.cyl((-size * 0.30, 0, -size * 0.62), (size * 0.30, 0, -size * 0.62), size * 0.035, STEEL, segs=6)
    p.cyl((0, 0, size * 0.16), (0, 0, size * 0.22), size * 0.10, STEEL, segs=8)
    return p


def grease_gun(L=0.40):
    p = Part()
    p.cyl((0, 0, -L * 0.18), (0, 0, L * 0.34), 0.026, RED, segs=12)
    p.cyl((0, 0, L * 0.34), (0, 0, L * 0.40), 0.014, STEEL, segs=8)
    p.cyl((0, 0, L * 0.40), (0.055, 0, L * 0.46), 0.007, STEEL, segs=6)
    p.cyl((0, 0, -L * 0.18), (0, 0, -L * 0.30), 0.020, DARK, segs=10)
    p.box((0.030, 0, -L * 0.36), (0.020, 0.026, 0.085), GRIP, rot=(0, -0.20, 0))
    p.cyl((0, 0, -L * 0.30), (0, 0, -L * 0.50), 0.006, STEEL, segs=6)
    return p


def hand_drill(L=0.26):
    p = Part()
    p.box((0, 0, L * 0.20), (0.075, 0.062, 0.095), DARK)               # motor body
    p.cyl((0.052, 0, L * 0.20), (0.098, 0, L * 0.20), 0.017, STEEL, segs=10)
    p.cyl((0.098, 0, L * 0.20), (0.150, 0, L * 0.20), 0.004, STEEL, segs=6)
    p.box((-0.006, 0, L * 0.00), (0.042, 0.048, 0.13), GRIP, rot=(0, 0.14, 0))
    p.box((0, 0, -L * 0.30), (0.062, 0.055, 0.045), DARK)              # battery
    return p


def socket_rail(n=6, pitch=0.036):
    p = Part()
    w = n * pitch
    p.box((0, 0, 0.028), (w, 0.014, 0.012), DARK)
    for i in range(n):
        x = -w / 2 + pitch * (i + 0.5)
        r = 0.011 + 0.0022 * i
        p.cyl((x, 0, 0.012), (x, 0, -0.020 - 0.004 * i), r, STEEL, segs=8)
        p.cyl((x, 0, -0.019 - 0.004 * i), (x, 0, -0.021 - 0.004 * i), r * 0.62, DARK, segs=6)
    return p


def wire_coil(r=0.10):
    p = Part()
    for k in range(3):
        p.ring((0, 0.006 * k - 0.006, 0), r - 0.006 * k, 0.0055, DARK, segs=14)
    return p


def work_glove_pair():
    p = Part()
    for s in (-1, 1):
        p.box((s * 0.035, 0, 0), (0.055, 0.020, 0.150), 'Tool | canvas glove', rot=(0, s * 0.10, 0))
        for f in range(3):
            p.box((s * 0.035 + (f - 1) * 0.017, 0, -0.095), (0.013, 0.016, 0.055),
                  'Tool | canvas glove')
    return p


PEGBOARD_TOOLS = [
    ('Wrench_24', lambda: combination_wrench(0.30, 0.040)),
    ('Wrench_19', lambda: combination_wrench(0.25, 0.033)),
    ('Wrench_13', lambda: combination_wrench(0.20, 0.026)),
    ('PipeWrench', pipe_wrench),
    ('BallPeenHammer', ball_peen_hammer),
    ('Mallet', mallet),
    ('PryBar', pry_bar),
    ('AdjustableSpanner', adjustable_spanner),
    ('TinSnips', tin_snips),
    ('Hacksaw', hacksaw),
    ('ScrewdriverFlat', lambda: screwdriver(0.26, True, RED)),
    ('ScrewdriverCross', lambda: screwdriver(0.22, False, BLUE)),
    ('TorqueWrench', torque_wrench),
    ('Calipers', calipers),
    ('CClamp', lambda: c_clamp(0.14)),
    ('GreaseGun', grease_gun),
    ('HandDrill', hand_drill),
    ('SocketRail', lambda: socket_rail(6, 0.038)),
    ('WireCoil', lambda: wire_coil(0.105)),
    ('Gloves', work_glove_pair),
]


# ================================================================ bench clutter

def bench_vise(w=0.18):
    p = Part()
    p.box((0, 0, 0.030), (w * 0.95, w * 0.80, 0.060), DARK)            # base
    p.cyl((0, 0, 0.058), (0, 0, 0.075), w * 0.30, DARK, segs=12)       # swivel
    p.box((0, w * 0.10, 0.130), (w * 0.72, 0.045, 0.110), BLUE)        # fixed jaw
    p.box((0, -w * 0.16, 0.130), (w * 0.72, 0.042, 0.100), BLUE)       # sliding jaw
    p.box((0, w * 0.10, 0.190), (w * 0.74, 0.030, 0.016), STEEL)
    p.cyl((0, -w * 0.16, 0.130), (0, -w * 0.95, 0.130), 0.011, STEEL, segs=8)
    p.cyl((-0.075, -w * 0.95, 0.130), (0.075, -w * 0.95, 0.130), 0.008, STEEL, segs=6)
    for s in (-1, 1):
        p.sphere((s * 0.078, -w * 0.95, 0.130), 0.011, STEEL)
    return p


def toolbox(open_lid=True, w=0.46, d=0.22, h=0.20):
    p = Part()
    p.box((0, 0, h * 0.5), (w, d, h), RED)
    p.box((0, 0, h * 0.16), (w * 1.02, d * 1.02, 0.012), DARK)
    if open_lid:
        p.box((0, d * 0.48, h * 1.34), (w, 0.014, h * 0.86), RED, rot=(-0.55, 0, 0))
        p.box((0, 0, h + 0.020), (w * 0.94, d * 0.86, 0.014), DARK)    # tray
        for i in range(5):                                             # loose sockets
            p.cyl((-w * 0.36 + i * w * 0.18, 0.02, h + 0.045),
                  (-w * 0.36 + i * w * 0.18, 0.02, h + 0.028 + 0.006 * i),
                  0.011 + 0.001 * i, STEEL, segs=8)
        p.box((w * 0.20, -0.05, h + 0.038), (0.16, 0.030, 0.030), STEEL, rot=(0, 0, 0.4))
    else:
        p.box((0, 0, h + 0.020), (w * 1.03, d * 1.03, 0.040), RED)
    p.cyl((-w * 0.24, 0, h + 0.062), (w * 0.24, 0, h + 0.062), 0.008, STEEL, segs=6)
    for s in (-1, 1):
        p.cyl((s * w * 0.24, 0, h + 0.062), (s * w * 0.24, 0, h + 0.028), 0.006, STEEL, segs=6)
    return p


def oil_can(h=0.20):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h * 0.62), 0.055, BRASS, segs=14)
    p.cyl((0, 0, h * 0.62), (0, 0, h * 0.70), 0.030, BRASS, r1=0.018, segs=12)
    p.cyl((0, 0, h * 0.70), (0.10, 0, h * 1.16), 0.0055, STEEL, segs=8)
    p.box((0, -0.048, h * 0.32), (0.055, 0.012, 0.030), STEEL, rot=(0.3, 0, 0))
    return p


def rag():
    p = Part()
    for i in range(4):
        a = i * 0.7
        p.box((0.035 * math.cos(a), 0.035 * math.sin(a), 0.012 + 0.006 * (i % 2)),
              (0.15, 0.11, 0.016), 'Tool | oily rag', rot=(0.12 * (i % 2), 0.10, a))
    return p


def fastener_tin(h=0.11, r=0.055):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h), r, STEEL, segs=14)
    p.cyl((0, 0, h * 0.86), (0, 0, h * 0.90), r * 1.04, DARK, segs=14)
    for i in range(9):                                                 # heaped bolts
        a = TAU * i / 9
        p.hex((r * 0.5 * math.cos(a), r * 0.5 * math.sin(a), h + 0.008), 0.010, 0.010, STEEL)
    return p


def loose_bolts(n=7, seed=0):
    import random
    rr = random.Random(seed)
    p = Part()
    for _ in range(n):
        x, y = rr.uniform(-0.11, 0.11), rr.uniform(-0.07, 0.07)
        L = rr.uniform(0.028, 0.055)
        a = rr.uniform(0, TAU)
        p.cyl((x, y, 0.005), (x + L * math.cos(a), y + L * math.sin(a), 0.005),
              rr.uniform(0.004, 0.007), STEEL, segs=6)
        p.hex((x, y, 0.006), rr.uniform(0.008, 0.011), 0.007, DARK)
    return p


def work_lamp():
    p = Part()
    p.box((0, 0, 0.035), (0.075, 0.060, 0.070), DARK)                  # clamp foot
    p.cyl((0, 0, 0.070), (0.02, 0.01, 0.28), 0.010, STEEL, segs=8)
    p.cyl((0.02, 0.01, 0.28), (0.15, 0.05, 0.40), 0.009, STEEL, segs=8)
    p.cyl((0.15, 0.05, 0.40), (0.20, 0.06, 0.36), 0.055, DARK, r1=0.085, segs=12)
    p.cyl((0.195, 0.058, 0.365), (0.205, 0.062, 0.358), 0.055, 'Light | service sodium', segs=12)
    return p


def clipboard():
    p = Part()
    p.box((0, 0, 0.004), (0.23, 0.32, 0.008), DARK, rot=(0, 0, 0.25))
    p.box((0, 0, 0.010), (0.21, 0.29, 0.004), 'Markings | aged ivory', rot=(0, 0, 0.25))
    p.box((0, 0.13, 0.016), (0.10, 0.035, 0.014), STEEL, rot=(0, 0, 0.25))
    return p


def bracket_part():
    """A stripped airframe bracket sitting on the bench mid-repair."""
    p = Part()
    p.box((0, 0, 0.012), (0.26, 0.11, 0.024), 'Aircraft | load-bearing gunmetal')
    p.box((-0.10, 0, 0.055), (0.045, 0.10, 0.090), 'Aircraft | load-bearing gunmetal')
    p.box((0.10, 0, 0.048), (0.045, 0.10, 0.075), 'Aircraft | load-bearing gunmetal')
    for s in (-1, 1):
        p.cyl((s * 0.09, -0.055, 0.070), (s * 0.09, 0.055, 0.070), 0.014, DARK, segs=8)
    return p


# ================================================================ rack stock

def jerry_can(h=0.44):
    p = Part()
    p.box((0, 0, h * 0.5), (0.34, 0.16, h), 'Tool | olive drab')
    p.box((0, 0, h * 0.5), (0.30, 0.175, h * 0.62), 'Tool | olive drab')
    p.cyl((0.10, 0, h * 1.02), (0.10, 0, h * 1.10), 0.030, DARK, segs=10)
    p.cyl((-0.09, 0, h * 1.01), (0.02, 0, h * 1.01), 0.012, DARK, segs=6)
    return p


def lube_drum(h=0.58, r=0.20):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h), r, BLUE, segs=16)
    for z in (0.22, 0.50, 0.78):
        p.cyl((0, 0, h * z - 0.012), (0, 0, h * z + 0.012), r * 1.05, DARK, segs=16)
    p.cyl((0, 0, h), (0, 0, h + 0.020), r * 0.30, STEEL, segs=10)
    return p


def bucket(h=0.28, r=0.15):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h), r * 0.78, DARK, r1=r, segs=14, caps=True)
    p.cyl((0, 0, h - 0.014), (0, 0, h), r * 1.04, STEEL, segs=14)
    p.ring((0, 0, h + 0.06), r * 0.92, 0.006, STEEL, segs=12, arc=0.5, axis='Y')
    return p


def hose_coil(r=0.26, turns=4):
    p = Part()
    for k in range(turns):
        p.ring((0, 0, 0.020 + 0.036 * k), r - 0.016 * k, 0.017, 'Tool | rubber hose',
               segs=16, axis='Z')
    p.cyl((r - 0.016 * (turns - 1), 0, 0.020 + 0.036 * (turns - 1)),
          (r + 0.16, 0.06, 0.030), 0.017, 'Tool | rubber hose', segs=8)
    p.cyl((r + 0.14, 0.055, 0.030), (r + 0.20, 0.075, 0.030), 0.021, BRASS, segs=8)
    return p


def filter_cartridge(h=0.26, r=0.075):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h), r, 'Tool | olive drab', segs=12)
    p.cyl((0, 0, h - 0.018), (0, 0, h + 0.006), r * 1.06, DARK, segs=12)
    p.cyl((0, 0, -0.006), (0, 0, 0.014), r * 1.06, DARK, segs=12)
    p.box((0, -r, h * 0.55), (r * 0.9, 0.004, h * 0.30), 'Markings | aged ivory')
    return p


def panel_stack(n=5, w=1.10, d=0.62):
    p = Part()
    for i in range(n):
        p.box((0.008 * i, 0.006 * i, 0.010 + 0.019 * i), (w, d, 0.016),
              'Metal | exposed edges' if i % 2 else 'Armor | oxidised oxblood',
              rot=(0, 0, 0.02 * (i - n / 2)))
    return p


def cable_spool(r=0.24, w=0.30):
    p = Part()
    for s in (-1, 1):
        p.cyl((0, s * w * 0.5, 0), (0, s * (w * 0.5 - 0.022), 0), r, WOOD, segs=16)
    p.cyl((0, -w * 0.42, 0), (0, w * 0.42, 0), r * 0.42, WOOD, segs=12)
    for k in range(5):
        p.ring((0, -w * 0.30 + k * w * 0.15, 0), r * 0.60, 0.014, DARK, segs=14, axis='X')
    return p


def part_tray(w=0.44, d=0.30, h=0.075):
    p = Part()
    p.box((0, 0, 0.008), (w, d, 0.016), DARK)
    for sx, sy, ww, dd in ((0, 1, w, 0.014), (0, -1, w, 0.014), (1, 0, 0.014, d), (-1, 0, 0.014, d)):
        p.box((sx * w * 0.5, sy * d * 0.5, h * 0.5), (ww, dd, h), DARK)
    for i in range(4):
        p.hex((-w * 0.30 + i * w * 0.20, 0.03, 0.026), 0.017, 0.020, STEEL)
    p.cyl((w * 0.10, -0.07, 0.024), (w * 0.30, -0.05, 0.024), 0.009, STEEL, segs=6)
    return p


def crate_wood(w=0.62, d=0.46, h=0.40):
    p = Part()
    p.box((0, 0, h * 0.5), (w, d, h), WOOD)
    for z in (0.12, 0.88):
        p.box((0, 0, h * z), (w * 1.02, d * 1.02, 0.030), 'Tool | olive drab')
    p.box((0, -d * 0.51, h * 0.52), (w * 0.42, 0.004, h * 0.20), 'Markings | aged ivory')
    return p


def gear_pin_rack(n=5):
    p = Part()
    p.box((0, 0, 0.020), (0.60, 0.20, 0.040), DARK)
    for i in range(n):
        x = -0.24 + i * 0.12
        p.cyl((x, 0, 0.040), (x, 0, 0.040 + 0.28 + 0.03 * (i % 3)), 0.020, STEEL, segs=10)
        p.cyl((x, 0, 0.040 + 0.28 + 0.03 * (i % 3)),
              (x, 0, 0.052 + 0.28 + 0.03 * (i % 3)), 0.028, DARK, segs=10)
    return p


def tool_cart(w=0.78, d=0.50, h=0.92):
    """Wheeled trolley - the one prop that reads instantly as 'someone works here'."""
    p = Part()
    p.box((0, 0, h * 0.55), (w, d, h * 0.78), RED)
    p.box((0, 0, h + 0.020), (w * 1.06, d * 1.06, 0.036), DARK)        # worktop
    for i in range(4):                                                  # drawer fronts
        z = h * 0.24 + i * h * 0.17
        p.box((0, -d * 0.51, z), (w * 0.92, 0.016, h * 0.14), RED)
        p.cyl((-w * 0.22, -d * 0.53, z), (w * 0.22, -d * 0.53, z), 0.010, STEEL, segs=6)
    p.cyl((-w * 0.48, -d * 0.40, h + 0.16), (w * 0.48, -d * 0.40, h + 0.16), 0.014, STEEL, segs=8)
    for s in (-1, 1):
        p.cyl((s * w * 0.48, -d * 0.40, h + 0.16), (s * w * 0.48, -d * 0.40, h + 0.038),
              0.012, STEEL, segs=6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl((sx * w * 0.38, sy * d * 0.34, 0.055), (sx * w * 0.38, sy * d * 0.34, 0.055),
                  0.055, DARK, segs=10)
            p.cyl((sx * w * 0.38, sy * d * 0.34 - 0.020, 0.055),
                  (sx * w * 0.38, sy * d * 0.34 + 0.020, 0.055), 0.055, GRIP, segs=10)
    return p


# ================================================================ aging props

def dust_drift(length=3.0, width=0.9, height=0.16, seed=0, mat='Mars | iron oxide dust'):
    """A low wind-blown ridge of fines.  Built as a triangle fan so it can hug a
    wall without looking like a wedge someone dropped there."""
    import random
    rr = random.Random(seed)
    p = Part()
    n = 7
    bm = p.bm
    mi = p.slot(mat)
    base, crest = [], []
    for i in range(n + 1):
        t = i / n
        x = (t - 0.5) * length
        taper = math.sin(math.pi * t) ** 0.7
        base.append(bm.verts.new((x, width * (0.55 + 0.45 * rr.random()) * taper, 0.0)))
        crest.append(bm.verts.new((x + rr.uniform(-0.05, 0.05) * length,
                                   width * 0.06 * taper,
                                   height * taper * (0.7 + 0.6 * rr.random()))))
    edge = [bm.verts.new((( i / n - 0.5) * length, 0.0, 0.0)) for i in range(n + 1)]
    for i in range(n):
        for a, b in ((base, crest), (crest, edge)):
            f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            f.material_index = mi
    return p


def debris_chunk(size=0.10, seed=0, mat='Mars | basalt outcrop'):
    import random
    rr = random.Random(seed)
    p = Part()
    r = p.sphere((0, 0, 0), size, mat, u=6, v=4)
    for v in r['verts']:
        v.co.x *= rr.uniform(0.6, 1.5)
        v.co.y *= rr.uniform(0.6, 1.5)
        v.co.z *= rr.uniform(0.35, 0.9)
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))) * size * 0.22
    return p


def broken_panel(w=0.9, d=0.6, seed=0):
    import random
    rr = random.Random(seed)
    p = Part()
    p.box((0, 0, 0.008), (w, d, 0.016), 'Metal | exposed edges',
          rot=(rr.uniform(-0.06, 0.06), rr.uniform(-0.05, 0.05), rr.uniform(0, TAU)))
    p.box((w * 0.36, d * 0.30, 0.030), (w * 0.34, d * 0.30, 0.014), 'Damage | localized fracture rust',
          rot=(0.35, 0.12, rr.uniform(0, TAU)))
    return p


def dropped_cable(a, b, sag=0.5, segs=8, r=0.022, mat='Mechanisms | carbon black'):
    """Catenary-ish hanging cable between two anchor points."""
    p = Part()
    A, Bv = Vector(a), Vector(b)
    pts = []
    for i in range(segs + 1):
        t = i / segs
        pt = A.lerp(Bv, t)
        pt.z -= sag * math.sin(math.pi * t)
        pts.append(pt)
    for u, v in zip(pts, pts[1:]):
        p.cyl(u, v, r, mat, segs=6)
    return p


def puddle(r=0.9, seed=0, mat='Floor | dried hydraulic oil'):
    """Flat irregular disc; sits 6 mm off the slab so it never z-fights."""
    import random
    rr = random.Random(seed)
    p = Part()
    bm = p.bm
    mi = p.slot(mat)
    n = 14
    c = bm.verts.new((0, 0, 0))
    ring = []
    for i in range(n):
        a = TAU * i / n
        rad = r * rr.uniform(0.62, 1.0)
        ring.append(bm.verts.new((rad * math.cos(a), rad * math.sin(a), 0)))
    for i in range(n):
        f = bm.faces.new((c, ring[i], ring[(i + 1) % n]))
        f.material_index = mi
    return p


def tipped_barrel(h=0.86, r=0.28):
    p = Part()
    p.cyl((0, 0, 0), (0, 0, h), r, 'Damage | rusted copper', segs=16)
    for z in (0.18, 0.5, 0.82):
        p.cyl((0, 0, h * z - 0.014), (0, 0, h * z + 0.014), r * 1.04, DARK, segs=16)
    return p
