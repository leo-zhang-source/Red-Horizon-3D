"""P38 temporary-camera original-light preview; never saves the candidate scene."""
import hashlib
import json
import resource
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent.parent
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
result = json.loads((HERE / "data/build_result.json").read_text())
candidate = ROOT / result["candidate"]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate) == result["candidate_sha256"]
bpy.ops.wm.open_mainfile(filepath=str(candidate))
scene = bpy.context.scene
assert len(bpy.data.objects) == 1943
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x = 800
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
views = {
    "carrier06_top": ((-25, 87, 345), (-25, 87, 238.5), 58),
    "carrier06_low": ((-70, 220, 234), (-25, 87, 238.4), 58),
    "full_core": ((280, 570, 375), (0, -30, 247), 530),
}
metrics = {}
for name, (location, target, scale) in views.items():
    camera_data = bpy.data.cameras.new("P38.preview." + name)
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = scale
    camera_data.clip_start = 0.1
    camera_data.clip_end = 10000
    scene.camera = camera
    destination = HERE / "renders/preview" / (name + ".png")
    scene.render.filepath = str(destination)
    started = time.monotonic()
    bpy.ops.render.render(write_still=True)
    metrics[name] = {"image": str(destination.relative_to(ROOT)), "sha256": sha(destination), "seconds": time.monotonic() - started,
                     "camera": location, "target": target, "ortho_scale": scale}
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)
assert sha(candidate) == result["candidate_sha256"]
report = {"candidate_sha256": result["candidate_sha256"], "views": metrics,
          "settings": "original materials/lights/world; temporary cameras; Cycles CPU 12 samples 800x600 denoised; no hidden objects",
          "limitations": "early visual review only; occluded geometry and full technical checks pending",
          "peak_rss_bytes_macos": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          "blender": bpy.app.version_string}
(HERE / "data/render_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report))
