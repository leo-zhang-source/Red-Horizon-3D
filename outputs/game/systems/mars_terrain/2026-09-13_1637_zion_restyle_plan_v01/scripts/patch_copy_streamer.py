#!/usr/bin/env python3
"""Plan copy only: add prototype hooks to the COPY's mars_terrain_streamer.gd and install the prototype files.

The real godot_project is never touched. Hooks (plain vars, set before the node enters the tree):
generator_script, terrain_shader, rock_material_override. With all three null the copy behaves exactly as v01.
Usage: python3 patch_copy_streamer.py <batch dir>
"""
from pathlib import Path
import hashlib, shutil, sys

batch = Path(sys.argv[1]).resolve()
copy = batch / 'temp/godot_copy'
real = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists()) / 'godot_project'
assert copy.resolve() != real.resolve()
target = copy / '场景/火星地表/mars_terrain_streamer.gd'
src = target.read_text()
edits = [
    ('var generator: Generator\n', 'var generator # plan copy: may be a prototype generator\n'),
    ('@export var enabled := true\n', '@export var enabled := true\n## Plan copy only: prototype overrides, set before the node enters the tree.\nvar generator_script: Script = null\nvar terrain_shader: Shader = null\nvar rock_material_override: Material = null\n'),
    ('\t_material.shader = SHADER\n', '\t_material.shader = terrain_shader if terrain_shader else SHADER\n'),
    ('\tgenerator = Generator.new(_s, seed_value)\n', '\tgenerator = generator_script.new(_s, seed_value) if generator_script else Generator.new(_s, seed_value)\n'),
    ('\t_rock_meshes = RockMeshes.build(seed_value, _rock_material)\n', '\t_rock_meshes = RockMeshes.build(seed_value, rock_material_override if rock_material_override else _rock_material)\n'),
    ('\t\t_material.set_shader_parameter("haze_density", env.fog_density if env.fog_enabled else 0.0)\n',
     '\t\t_material.set_shader_parameter("haze_density", env.fog_density if env.fog_enabled else 0.0)\n'
     '\tif rock_material_override is ShaderMaterial:\n'
     '\t\tfor p in ["fade_end", "fade_start", "horizon_color", "horizon_energy", "haze_color", "haze_energy", "haze_density"]:\n'
     '\t\t\t(rock_material_override as ShaderMaterial).set_shader_parameter(p, _material.get_shader_parameter(p))\n'),
]
# The untyped generator breaks := inference in _update_collision (attempt 1 parse error): give explicit types.
edits += [
    ('\t\tvar step := generator.lod_step(0)\n', '\t\tvar step: float = generator.lod_step(0)\n'),
    ('\t\tvar side := generator.resolutions[0] + 1\n', '\t\tvar side: int = generator.resolutions[0] + 1\n'),
]
for old, new in edits:
    if new in src:
        continue
    assert src.count(old) == 1, old
    src = src.replace(old, new)
target.write_text(src)
plan = copy / '_plan'
plan.mkdir(exist_ok=True)
for f in (batch / 'workfiles/prototype').iterdir():
    shutil.copy2(f, plan / f.name)
for f in (batch / 'scripts').glob('*.gd'):
    shutil.copy2(f, plan / f.name)
print('patched', target, hashlib.sha256(target.read_bytes()).hexdigest()[:12])
print('installed', sorted(p.name for p in plan.iterdir()))
