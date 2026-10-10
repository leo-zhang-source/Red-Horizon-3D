import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


changed_here = {
    'AGENTS.md', 'README.md', 'docs/PROJECT_BOUNDARIES.md',
    'docs/HANGAR_INTRO_PROGRESS.md', 'docs/run_registry.json',
    'godot_project/场景/机库开场3D/hangar_intro_3d.gd',
    'godot_project/场景/机库开场3D/README.md',
}
inputs = json.loads((RUN / 'data/inputs.json').read_text())
scene = 'godot_project/场景/机库开场3D/hangar_intro_3d.tscn'
baseline = (RUN / 'backups' / scene).read_text()
expected_scene = baseline.replace('load_steps=4', 'load_steps=5').replace(
    '[node name="HangarIntro3D"',
    '[ext_resource type="PackedScene" path="res://场景/火星地表/mars_terrain.tscn" id="4_terrain"]\n\n[node name="HangarIntro3D"'
) + '\n[node name="MarsTerrain" parent="." instance=ExtResource("4_terrain")]\n'
assert [s for s in (ROOT / scene).read_text().splitlines() if s.strip()] == [
    s for s in expected_scene.splitlines() if s.strip()
], 'Unexpected concurrent scene change'
unchanged = []
for name, original in inputs.items():
    if name not in changed_here and name != scene:
        assert digest(ROOT / name) == original, name
        unchanged.append(name)
assert 'window/stretch/' not in (ROOT / 'godot_project/project.godot').read_text()
assert (ROOT / 'current/hangar_intro').resolve() == RUN
tests = {}
for name in ['launch_validation', 'launch_input', 'ground_regression', 'preflight_validation_final']:
    data = json.loads((RUN / 'data' / (name + '.json')).read_text())
    assert not data['failures'], name
    tests[name] = data['checks']
assert sum(tests.values()) == 468
launch = json.loads((RUN / 'data/launch_validation.json').read_text())
assert launch['block_count'] == 0 and not launch['camera_overlaps'] and not launch['camera_sweeps']
route = json.loads((RUN / 'data/route_final_geometry.json').read_text())
for key in ['aircraft_world_intersections', 'door_surface_intrusions', 'door_interior_vertices']:
    assert not route[key], key
assert len(json.loads((RUN / 'data/collision_build.json').read_text())['meshes']) == 343
body = ROOT / 'godot_project/场景/机库开场3D/data/launch/aircraft_body.scn'
assert digest(body) == digest(RUN / 'data/aircraft_launch_body.scn')
capture = Path(json.loads((RUN / 'data/capture_project.json').read_text())['path'])
matched_capture = []
for directory in ['场景/机库开场3D', '场景/火星地表']:
    for path in (ROOT / 'godot_project' / directory).rglob('*'):
        if path.is_file() and path.suffix in ['.gd', '.tscn', '.tres', '.gdshader', '.json', '.scn']:
            relative = path.relative_to(ROOT / 'godot_project')
            assert digest(path) == digest(capture / relative), str(relative)
            matched_capture.append(str(relative))
probe = shutil.which('ffprobe') or '/opt/homebrew/bin/ffprobe'
video = json.loads(subprocess.check_output([
    probe, '-v', 'error', '-show_entries', 'stream=width,height,nb_frames:format=duration',
    '-of', 'json', str(RUN / 'previews/hangar_launch.mp4')
]))
assert float(video['format']['duration']) > 15
result = {
    'protected_unchanged': unchanged,
    'concurrent_scene_change': 'Only documented MarsTerrain instance from terrain v01; preserved',
    'runtime_checks': tests, 'total_runtime_checks': sum(tests.values()),
    'capture_matches_current_files': matched_capture,
    'route_samples': len(route['samples']), 'video': video,
    'scope': 'Stages 1–4, EXIT_READY outside hangar; no free flight or hardware RT/performance claim',
}
(RUN / 'data/delivery_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
