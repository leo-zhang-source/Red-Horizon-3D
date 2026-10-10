"""Re-export the v09 animated scene with the Color Ramp material fix.

The peer session's export (scripts/export_assets.py in the v09 batch) produced correct
geometry, skeleton and the four actions, but reproduced the white-material bug: 18 of 39
materials get baseColorFactor (1,1,1) because their Base Color is driven by a Color Ramp
that glTF cannot represent. This re-runs their exact export options with the ramp baked
to its midpoint first, and drops the 21 cameras / 1 light so main.tscn owns the lighting.

Overwrites the GLBs in place so res:// paths the test scenes already load stay valid.
"""
import bpy, json, struct, sys
from pathlib import Path

B = Path(__file__).resolve().parents[1]
P = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
V09 = P / 'outputs/art/assets/robot_arm/2026-09-08_1735_robot_arm_animation_v09'
DEST = P / 'godot_project/assets'

sys.path.insert(0, str(B / 'scripts'))
from export_godot_v02 import flatten          # the ramp-baking helper, unchanged

bpy.ops.wm.open_mainfile(filepath=str(V09 / 'models/Red_Horizon_ARES07_Aircraft_v09.blend'))
s = bpy.context.scene
s.frame_set(1)
rig = bpy.data.objects['RIG_RobotArm']
ex = bpy.data.collections['EXPORT_RobotArm']
author = bpy.data.collections['AUTHOR_RobotArm']

mats = [flatten(m) for m in bpy.data.materials]
print('MATERIALS_FLATTENED', len(mats))

# Peer's options verbatim, except cameras/lights: main.tscn rebuilds those natively.
options = {'export_format': 'GLB', 'use_selection': True, 'export_animations': True,
           'export_animation_mode': 'ACTIONS', 'export_anim_single_armature': True,
           'export_force_sampling': True, 'export_frame_step': 1, 'export_frame_range': False,
           'export_anim_slide_to_zero': True, 'export_optimize_animation_size': False,
           'export_rest_position_armature': True, 'export_current_frame': True,
           'export_reset_pose_bones': True, 'export_skins': True, 'export_def_bones': False,
           'export_apply': True, 'export_yup': True, 'export_extras': True,
           'export_cameras': False, 'export_lights': False, 'export_merge_animation': 'ACTION'}

WANT_ANIMS = {'Robot_Deploy_OneShot', 'Robot_Work_Loop',
              'Robot_Retract_OneShot', 'Robot_Maintenance_Full_OneShot'}
report = []
for stem, full in [('RobotArm_ARES_Service_v09', False), ('Red_Horizon_ARES07_Aircraft_v09', True)]:
    bpy.ops.object.select_all(action='DESELECT')
    target = [o for o in s.objects if o not in list(author.objects)] if full else list(ex.objects)
    for o in target:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    s.frame_set(1)
    path = DEST / f'{stem}.glb'
    res = bpy.ops.export_scene.gltf(filepath=str(path), **options)
    if 'FINISHED' not in res:
        raise RuntimeError(f'{stem}: {res}')
    raw = path.read_bytes()
    jlen = struct.unpack_from('<I', raw, 12)[0]
    j = json.loads(raw[20:20 + jlen])
    names = {a['name'] for a in j.get('animations', [])}
    white = sum(1 for m in j.get('materials', [])
                if all(abs(c - 1) < 0.02
                       for c in m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[:3]))
    # Keep the peer's own acceptance criteria intact.
    assert names == WANT_ANIMS, names
    assert len(j.get('skins', [])) >= 1
    assert any(n.get('name') == 'SOCKET_FX_EngineContact' for n in j['nodes'])
    assert white == 0, f'{stem}: {white} white materials remain'
    assert not j.get('cameras'), 'cameras should be excluded'
    report.append({'file': stem + '.glb', 'size': path.stat().st_size,
                   'nodes': len(j['nodes']), 'meshes': len(j['meshes']),
                   'materials': len(j.get('materials', [])), 'white_materials': white,
                   'animations': sorted(names), 'skins': len(j['skins']),
                   'cameras': len(j.get('cameras', [])),
                   'lights': len(j.get('extensions', {}).get('KHR_lights_punctual', {}).get('lights', []))})
    print('EXPORTED', json.dumps(report[-1]), flush=True)

(B / 'data/v09_reexport.json').write_text(json.dumps(
    {'source_blend': str(V09 / 'models/Red_Horizon_ARES07_Aircraft_v09.blend'),
     'options': options, 'outputs': report}, indent=2, ensure_ascii=False))
