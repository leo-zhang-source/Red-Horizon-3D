"""Fixed review shots so v08 and v10 can be compared frame for frame."""
import sys, math, json
from pathlib import Path
import bpy
from mathutils import Vector

ARGV = sys.argv[sys.argv.index('--') + 1:]
def arg(n, d=None): return ARGV[ARGV.index(n) + 1] if n in ARGV else d

OUTDIR = Path(arg('--outdir')); OUTDIR.mkdir(parents=True, exist_ok=True)
SAMPLES = int(arg('--samples', '48'))
W, H = (int(x) for x in arg('--res', '1120x630').split('x'))
ONLY = arg('--only')

SHOTS = {
    '01_toolwall':  ((-10.05, 1.35, 1.62), (-10.05, 3.62, 1.68), 42),
    '02_bench_top': ((-10.90, 2.15, 1.72), (-9.85, 3.45, 1.15), 34),
    '03_racks':     ((-12.90, 18.10, 1.85), (-13.20, 22.30, 1.70), 32),
    '04_player':    ((0.20, -18.60, 1.62), (0.60, -2.00, 2.40), 30),
    '05_floor':     ((3.40, -12.60, 1.55), (-1.20, -20.50, 0.05), 34),
    '06_damagebay': ((-6.00, 9.00, 2.60), (-15.50, 20.50, 3.20), 30),
    '07_wide':      ((14.20, -24.00, 8.40), (-2.00, 6.00, 2.00), 26),
    '08_door':      ((0.00, -26.00, 1.62), (0.00, -34.00, 3.20), 30),
    '09_cart':      ((-7.20, -6.40, 1.55), (-9.60, -4.30, 0.55), 36),
    '10_aircraft':  ((-3.60, -7.20, 2.05), (1.60, -1.60, 2.20), 45),
    # from behind the arm: anything on the -Y side sits inside the airframe
    '11_robotarm':  ((4.20, 8.20, 2.60), (5.40, 3.90, 1.80), 45),
}

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
except Exception as e:
    print('GPU setup skipped:', e)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'

# v08 binds its 19 cameras to timeline markers, and a bound marker overrides
# scene.camera at render time.  Clear them or every shot comes out of Camera_01.
for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)

cd = bpy.data.cameras.new('ChkCam'); cam = bpy.data.objects.new('ChkCam', cd)
sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36

for name, (eye, tgt, lens) in SHOTS.items():
    if ONLY and ONLY not in name:
        continue
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    sc.render.filepath = str(OUTDIR / name)
    bpy.ops.render.render(write_still=True)
    print('SHOT_OK', name)
print('RENDER_DONE', OUTDIR)
