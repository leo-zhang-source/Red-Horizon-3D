"""Build the shot list for _multishot.gd / _skyfit.gd from the exported camera data.

Note the basis convention flip: the .tscn float form of Transform3D is row-major,
but GDScript's Basis(Vector3, Vector3, Vector3) takes axis vectors (columns), so
the rows coming out of Blender are transposed here.
"""
import json, math, sys
from pathlib import Path

B = Path(__file__).resolve().parents[1]
SRC = json.loads((B / 'data/godot_scene_source.json').read_text())
W, H = 1600, 1000
WANT = [('Camera_01_Player_175cm', '10_Player_v02'),
        ('Camera_02_Elevated_Layout', '11_Elevated_v02'),
        ('Camera_03_ControlRoom', '12_ControlRoom_v02'),
        ('Camera_05_DamagedDoor', '13_DamagedDoor_v02')]
by = {c['name']: c for c in SRC['cameras']}
shots = []
for name, out in WANT:
    c = by[name]
    v = math.degrees(2 * math.atan(math.tan(math.radians(c['h_fov_deg']) / 2) / (W / H)))
    b = c['transform']['basis']
    shots.append({'file': out, 'source_camera': name,
                  'basis': [[b[0][i], b[1][i], b[2][i]] for i in range(3)],
                  'origin': c['transform']['origin'], 'fov': round(v, 4)})
out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else B / 'temp/shots.json'
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps({'shots': shots}, indent=1))
print('SHOTS %d -> %s' % (len(shots), out_path))
