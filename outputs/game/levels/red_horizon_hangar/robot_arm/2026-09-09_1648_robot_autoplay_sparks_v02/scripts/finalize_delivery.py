from pathlib import Path
import hashlib
import json
import shutil

BATCH = Path(__file__).resolve().parent.parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
PROJECT = ROOT / 'godot_project'

for name in ['robot_arm.gd', 'robot_arm.tscn', 'hangar_with_robot.tscn', 'hangar_with_robot.gd']:
    shutil.copy2(PROJECT / 'robot_arm' / name, BATCH / 'scripts' / name)
shutil.copy2(PROJECT / 'robot_arm/README.md', BATCH / 'reports/README.md')
for name in ['validation', 'integration_regression']:
    assert not json.loads((BATCH / 'data' / (name + '.json')).read_text())['failures']
for path in (BATCH / 'logs').glob('*.log'):
    log = path.read_text()
    assert 'SCRIPT ERROR' not in log and 'ERROR:' not in log, path
assert 'run/main_scene="res://robot_arm/hangar_with_robot.tscn"' in (PROJECT / 'project.godot').read_text()

registry_path = ROOT / 'docs/run_registry.json'
registry = json.loads(registry_path.read_text())
registry['runs'][BATCH.name] = {
    'title': '机械臂主场景自动重播与接触火花', 'status': 'current', 'version': 'v02',
    'source_runs': ['2026-09-09_1541_robot_godot_integration_v01', '2026-09-09_1642_robot_mac_controls_v01'],
    'primary_outputs': ['reports/autoplay_sparks.md', 'scripts/robot_arm.gd', 'scripts/hangar_with_robot.tscn', 'renders/preview/contact_sparks.png'],
    'tags': ['godot', 'robot_arm', 'animation', 'autoplay', 'sparks']}
registry['runs'].setdefault('2026-09-09_1642_robot_mac_controls_v01', {
    'title': '机械臂 Mac 数字键控制', 'status': 'integrated', 'version': 'v01',
    'source_runs': ['2026-09-09_1541_robot_godot_integration_v01'],
    'primary_outputs': ['reports/mac_controls.md', 'scripts/robot_arm.gd'],
    'tags': ['godot', 'robot_arm', 'mac', 'controls']})
registry['runs']['2026-09-09_1541_robot_godot_integration_v01']['status'] = 'integrated'
registry['current']['robot_integration'] = BATCH.name
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n')
link = ROOT / 'current/robot_integration'
if link.is_symlink():
    link.unlink()
link.symlink_to(Path('..') / BATCH.relative_to(ROOT))
files = [PROJECT / 'robot_arm' / n for n in ['robot_arm.gd', 'robot_arm.tscn', 'hangar_with_robot.tscn', 'README.md']]
manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(BATCH / 'data/delivery_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('Delivery registered and current pointer updated')
