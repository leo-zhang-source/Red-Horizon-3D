"""Fast Workbench render from the same camera, purely to verify the Godot framing."""
import bpy
from pathlib import Path
B = Path(__file__).resolve().parents[1]; P = next(p for p in B.parents if (p / 'AGENTS.md').is_file())
bpy.ops.wm.open_mainfile(filepath=str(P/'outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend'))
sc = bpy.context.scene
cam = bpy.data.objects['Camera_01_Player_175cm']
sc.camera = cam
print('CAMDATA lens=%.3f sensor=%.3f fit=%s shift=%.4f,%.4f' % (
    cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit,
    cam.data.shift_x, cam.data.shift_y))
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 1000, 100
sc.render.film_transparent = False
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.render.filepath = str(B/'renders/preview/00_Blender_framing_reference.png')
bpy.ops.render.render(write_still=True)
print('REFERENCE_OK')
