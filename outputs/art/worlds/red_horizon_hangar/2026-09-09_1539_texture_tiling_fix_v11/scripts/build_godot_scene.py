"""Generate project.godot + main.tscn from the real v08 light/camera data.

Blender area lights have no Godot equivalent, so each one becomes a Spot (when it
aims somewhere specific) or an Omni (when it is a broad fill). Watt -> energy uses
a single global knob, ENERGY_K, so the whole rig can be re-balanced in one place.
"""
import json, math, sys


class Vector:
    """Tiny 3-vector so this script stays dependency-free."""

    def __init__(self, v):
        self.v = [float(x) for x in v]

    def __neg__(self):
        return Vector([-x for x in self.v])

    def dot(self, o):
        return sum(a * b for a, b in zip(self.v, o.v))

    def cross(self, o):
        a, b = self.v, o.v
        return Vector([a[1] * b[2] - a[2] * b[1],
                       a[2] * b[0] - a[0] * b[2],
                       a[0] * b[1] - a[1] * b[0]])

    def unit(self):
        n = math.sqrt(self.dot(self)) or 1.0
        return Vector([x / n for x in self.v])
from pathlib import Path

B = Path(__file__).resolve().parents[1]
SRC = json.loads((B / 'data/godot_scene_source.json').read_text())
PROJ = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else B / 'godot_project'
GLB_NAME = (sys.argv[sys.argv.index('--glb') + 1] if '--glb' in sys.argv
            else 'Red_Horizon_ARES07_Godot_v02.glb')
PROJECT_NAME = (sys.argv[sys.argv.index('--name') + 1] if '--name' in sys.argv
                else 'Red Horizon 3D - Lighting v02')

ENERGY_K = float(sys.argv[sys.argv.index('--energy-k') + 1]) if '--energy-k' in sys.argv else 0.09
AMBIENT = float(sys.argv[sys.argv.index('--ambient') + 1]) if '--ambient' in sys.argv else 0.30
CAM = sys.argv[sys.argv.index('--camera') + 1] if '--camera' in sys.argv else 'Camera_01_Player_175cm'
GI = sys.argv[sys.argv.index('--gi') + 1] if '--gi' in sys.argv else 'none'
FILL = float(sys.argv[sys.argv.index('--fill') + 1]) if '--fill' in sys.argv else 1.0
# A point light cannot stand in for a 13x8 m area panel at close range: the inverse
# square law over-concentrates it badly. WARM discounts the warm-dominant sources
# (all of which are the big panels) against the cool ceiling strips.
WARM = float(sys.argv[sys.argv.index('--warm') + 1]) if '--warm' in sys.argv else 1.0
GLOW = float(sys.argv[sys.argv.index('--glow') + 1]) if '--glow' in sys.argv else 0.35
# --player adds the walkable setup: baked hangar collision plus the CharacterBody3D.
PLAYER = '--player' in sys.argv
# 0 windowed, 2 maximised, 3 fullscreen. Maximised also makes the editor's embedded
# Game panel fill its dock instead of showing a small centred rectangle.
WINDOW_MODE = (int(sys.argv[sys.argv.index('--window-mode') + 1])
               if '--window-mode' in sys.argv else 0)
# Starting quality preset index for player/quality.gd (0 low .. 3 native).
# Measured fullscreen on this machine at 3420x2146: 46.7 / 31.4 / 18.6 / 12.9 fps.
# Native resolution is not playable at that window size, so a fullscreen build
# wants a lower default; F1 still cycles all four at runtime.
QUALITY_PRESET = (int(sys.argv[sys.argv.index('--quality-preset') + 1])
                  if '--quality-preset' in sys.argv else None)
INPUT_MAP = (sys.argv[sys.argv.index('--input-map') + 1]
             if '--input-map' in sys.argv else None)
# 1600x1000 matches the Blender review renders 1:1; the shipping project uses 16:9.
VIEW_W, VIEW_H = ((int(x) for x in sys.argv[sys.argv.index('--viewport') + 1].split('x'))
                  if '--viewport' in sys.argv else (1600, 1000))
VIEW_W, VIEW_H = int(VIEW_W), int(VIEW_H)

# name -> (godot node type, spot angle deg, range m, shadow, energy multiplier)
RIG = {
    'Mars_LowSun':              ('sun',   None, None, True,  1.0),
    'Mars_Entrance_Key':        ('spot',  62.0, 110.0, True,  1.0),
    'West_RoofBreach_Daylight': ('spot',  54.0,  50.0, True,  1.0),
    'Aircraft_Service_Key':     ('spot',  66.0,  34.0, True,  1.0),
    'Aircraft_Warm_Rim':        ('spot',  70.0,  30.0, False, 1.0),
    'ControlRoom_CeilingGlow':  ('spot',  70.0,  22.0, False, 1.0),
    'Hangar_SoftBounce':        ('omni',  None,  46.0, False, 0.8),
}
LAMP_DEFAULT = ('spot', 78.0, 30.0, False, 1.0)   # the 7 Lamp_Area_* ceiling fixtures
LAMP_SHADOW = {'Lamp_Area_-9_-7', 'Lamp_Area_9_-7'}


def xform(t):
    b, o = t['basis'], t['origin']
    # The 12-float Transform3D in .tscn feeds Basis(xx, xy, xz, yx, ...), which is
    # ROW-major -- not the x_axis/y_axis/z_axis column form of the Vector3 ctor.
    # Verified in-engine: writing columns here mirrors every aim vector in X.
    v = b[0] + b[1] + b[2] + list(o)
    return 'Transform3D(' + ', '.join('%.6g' % x for x in v) + ')'


def col(c, a=1.0):
    return 'Color(%.5g, %.5g, %.5g, %.5g)' % (c[0], c[1], c[2], a)


cam = next(c for c in SRC['cameras'] if c['name'] == CAM)
v_fov = math.degrees(2 * math.atan(math.tan(math.radians(cam['h_fov_deg']) / 2)
                                   / (VIEW_W / VIEW_H)))
exposure = 2.0 ** SRC['blender_exposure']          # Blender film exposure in EV

# --- project.godot -------------------------------------------------------
(PROJ / 'assets').mkdir(parents=True, exist_ok=True)
(PROJ / 'project.godot').write_text(f'''; Red Horizon 3D - Godot scene lighting v02.
; Generated by scripts/build_godot_scene.py; edit the script, not this file.

config_version=5

[application]

config/name="{PROJECT_NAME}"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.6")

[display]

window/size/viewport_width={VIEW_W}
window/size/viewport_height={VIEW_H}
window/size/mode={WINDOW_MODE}
window/size/resizable=true

[rendering]

renderer/rendering_method="forward_plus"
renderer/rendering_method.mobile="mobile"
lights_and_shadows/directional_shadow/soft_shadow_filter_quality=3
lights_and_shadows/positional_shadow/soft_shadow_filter_quality=3
anti_aliasing/quality/msaa_3d=2
''' + (Path(INPUT_MAP).read_text() if INPUT_MAP else ''), encoding='utf-8')

# --- main.tscn -----------------------------------------------------------
SDFGI_BLOCK = '''
sdfgi_enabled = true
sdfgi_use_occlusion = true
sdfgi_bounce_feedback = 1.0
sdfgi_cascades = 4
sdfgi_min_cell_size = 0.15
sdfgi_energy = 1.6
sdfgi_normal_bias = 1.4''' if GI == 'sdfgi' else ''

# The Blender world colour (below) cannot be used directly: Godot's AgX crushes a
# dark saturated value to near-black, and scaling its energy clips red long before
# green and blue arrive. _skyfit.gd probed a grid in-engine against the Cycles sky
# (200,175,160) and these are the winning values -> renders (223,180,158).
_wb = json.loads((B / 'data/source_lighting.json').read_text())['world_background']
_main = max(_wb, key=lambda x: x['strength'])
BLENDER_SKY = [round(c * _main['strength'], 5) for c in _main['color'][:3]]
SKY = [0.50, 0.42, 0.38]
SKY_ENERGY = 1.9

sub, nodes = [], []
sub.append(f'''[sub_resource type="Environment" id="Env"]
background_mode = 1
background_color = {col(SKY)}
background_energy_multiplier = {SKY_ENERGY:.4g}
ambient_light_source = 2
ambient_light_color = {col([0.30, 0.26, 0.28])}
ambient_light_energy = {AMBIENT:.4g}
reflected_light_source = 0
tonemap_mode = 4
tonemap_exposure = {exposure:.5g}
tonemap_white = 6.0
ssao_enabled = true
ssao_radius = 0.9
ssao_intensity = 1.4
ssao_power = 1.6
glow_enabled = true
glow_intensity = {GLOW:.4g}
glow_bloom = 0.02
glow_hdr_threshold = 1.95
fog_enabled = true
fog_light_color = {col([0.36, 0.22, 0.15])}
fog_light_energy = 0.7
fog_density = 0.0035
fog_sky_affect = 0.0
adjustment_enabled = true
adjustment_contrast = 1.04
adjustment_saturation = 1.06''' + SDFGI_BLOCK)

nodes.append('[node name="WorldEnvironment" type="WorldEnvironment" parent="."]\n'
             'environment = SubResource("Env")')

rig_log = []
for L in SRC['lights']:
    name = L['name']
    kind, angle, rng, shadow, mult = RIG.get(name, LAMP_DEFAULT)
    if name not in RIG and name in LAMP_SHADOW:
        shadow = True
    warm_bias = L['color'][0] - L['color'][2]
    energy = L['watts'] * ENERGY_K * mult * (WARM if warm_bias > 0.15 else 1.0)
    common = (f'transform = {xform(L["transform"])}\n'
              f'light_color = {col(L["color"])}\n'
              f'light_energy = {energy:.5g}\n'
              f'shadow_enabled = {"true" if shadow else "false"}')
    if kind == 'sun':
        energy = L['watts'] * mult * WARM   # SUN is already in irradiance units
        nodes.append(f'[node name="{name}" type="DirectionalLight3D" parent="."]\n'
                     f'transform = {xform(L["transform"])}\n'
                     f'light_color = {col(L["color"])}\n'
                     f'light_energy = {energy:.5g}\n'
                     f'shadow_enabled = true\n'
                     f'directional_shadow_max_distance = 260.0\n'
                     f'directional_shadow_blend_splits = true')
    elif kind == 'spot':
        nodes.append(f'[node name="{name}" type="SpotLight3D" parent="."]\n{common}\n'
                     f'shadow_bias = 0.06\n'
                     f'spot_range = {rng:.5g}\n'
                     f'spot_angle = {angle:.5g}\n'
                     f'spot_angle_attenuation = 0.55\n'
                     f'spot_attenuation = 1.0')
    else:
        nodes.append(f'[node name="{name}" type="OmniLight3D" parent="."]\n{common}\n'
                     f'shadow_bias = 0.06\n'
                     f'omni_range = {rng:.5g}\n'
                     f'omni_attenuation = 1.0')
    rig_log.append({'name': name, 'godot_type': kind, 'watts': L['watts'],
                    'energy': round(energy, 4), 'shadow': bool(shadow),
                    'spot_angle': angle, 'range': rng})

GI_FILL = [
    # name,                 position,            aim,            angle, range, color,                  energy
    ('GIFill_FloorBounce_Fore', (0.0, 0.35, 11.0), (0, 1, 0),      100.0, 34.0, (0.96, 0.90, 0.84),     170.0),
    ('GIFill_FloorBounce_Aft',  (0.0, 0.35, -7.0), (0, 1, 0),      100.0, 34.0, (0.86, 0.88, 0.95),     120.0),
    ('GIFill_BackWall',         (0.0, 6.5, -6.0),  (0, -0.15, -1), 105.0, 26.0, (0.80, 0.80, 0.88),      95.0),
]
for nm, pos, aim, ang, rng, c, en in GI_FILL:
    ax = Vector(aim); ay = Vector((0.0, 1.0, 0.0))
    if abs(ax.dot(ay)) > 0.99:
        ay = Vector((0.0, 0.0, 1.0))
    zc = (-ax).unit()                      # Godot lights shine down local -Z
    xc = ay.cross(zc).unit()
    yc = zc.cross(xc)
    rows = [[xc.v[i], yc.v[i], zc.v[i]] for i in range(3)]
    nodes.append(f'[node name="{nm}" type="SpotLight3D" parent="."]\n'
                 f'transform = {xform({"basis": rows, "origin": list(pos)})}\n'
                 f'light_color = {col(c)}\n'
                 f'light_energy = {en * FILL:.5g}\n'
                 f'light_specular = 0.15\n'
                 f'shadow_enabled = false\n'
                 f'spot_range = {rng:.5g}\n'
                 f'spot_angle = {ang:.5g}\n'
                 f'spot_angle_attenuation = 0.35\n'
                 f'spot_attenuation = 0.9')
    rig_log.append({'name': nm, 'godot_type': 'spot(GI stand-in)', 'watts': None,
                    'energy': round(en * FILL, 3), 'shadow': False,
                    'spot_angle': ang, 'range': rng})

nodes.append(f'[node name="{CAM}" type="Camera3D" parent="."]\n'
             f'transform = {xform(cam["transform"])}\n'
             # In player mode the review camera must not fight the player's own.
             f'current = {"false" if PLAYER else "true"}\n'
             f'fov = {v_fov:.5g}\n'
             f'near = 0.05\n'
             f'far = 900.0')
nodes.append('[node name="Scene" parent="." instance=ExtResource("1_glb")]')

if PLAYER:
    # One trimesh body for the whole hangar. Layer 1 is world, layer 2 is the player.
    nodes.append('[node name="WorldCollision" type="StaticBody3D" parent="."]\n'
                 'collision_layer = 1\n'
                 'collision_mask = 0')
    nodes.append('[node name="Shape" type="CollisionShape3D" parent="WorldCollision"]\n'
                 'shape = ExtResource("3_col")')
    # Spawn on the original Camera_01_Player_175cm spot, facing into the hangar.
    nodes.append('[node name="Player" parent="." instance=ExtResource("4_player")]\n'
                 'transform = Transform3D(0.961524, 0, 0.274721, 0, 1, 0, '
                 '-0.274721, 0, 0.961524, -5, 0.15, 17)')
    # 17 lights over a maximised 3420x1932 window is ~9 fps; let the player pick.
    quality_node = ('[node name="Quality" type="CanvasLayer" parent="."]\n'
                    'script = ExtResource("5_quality")')
    if QUALITY_PRESET is not None:
        quality_node += f'\nstart_preset = {QUALITY_PRESET}'
    nodes.append(quality_node)

if GI == 'voxel':
    nodes.append('[node name="HangarVoxelGI" type="VoxelGI" parent="."]\n'
                 'transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 7, 4)\n'
                 'size = Vector3(38, 17, 60)\n'
                 'data = ExtResource("2_vgi")')

vgi_res = ('[ext_resource type="VoxelGIData" path="res://hangar_voxelgi.res" id="2_vgi"]\n'
           if GI == 'voxel' else '')
player_res = ('[ext_resource type="ConcavePolygonShape3D" path="res://collision/hangar_collision.res" id="3_col"]\n'
              '[ext_resource type="PackedScene" path="res://player/player.tscn" id="4_player"]\n'
              '[ext_resource type="Script" path="res://player/quality.gd" id="5_quality"]\n'
              if PLAYER else '')

tscn = ('[gd_scene load_steps=%d format=3]\n\n'
        % (2 + len(sub) + (1 if GI == 'voxel' else 0) + (3 if PLAYER else 0))
        + f'[ext_resource type="PackedScene" path="res://assets/{GLB_NAME}" id="1_glb"]\n'
        + vgi_res + player_res + '\n'
        + '\n\n'.join(sub) + '\n\n'
        + '[node name="RedHorizon" type="Node3D"]\n\n'
        + '\n\n'.join(nodes) + '\n')
(PROJ / 'main.tscn').write_text(tscn, encoding='utf-8')

(B / 'data/light_rig.json').write_text(json.dumps(
    {'energy_k': ENERGY_K, 'ambient_energy': AMBIENT, 'tonemap': 'AgX',
     'tonemap_exposure': round(exposure, 5), 'camera': CAM,
     'camera_v_fov_deg': round(v_fov, 3), 'viewport': [VIEW_W, VIEW_H],
     'renderer': 'forward_plus', 'gi': GI, 'glow': GLOW, 'fill': FILL, 'warm': WARM,
     'sky_color': SKY, 'sky_energy': SKY_ENERGY, 'blender_world_color': BLENDER_SKY,
     'lights': rig_log},
    indent=2, ensure_ascii=False))
print('SCENE_OK lights=%d energy_k=%s ambient=%s vfov=%.2f exposure=%.4f'
      % (len(rig_log), ENERGY_K, AMBIENT, v_fov, exposure))
