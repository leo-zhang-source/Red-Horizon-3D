from pathlib import Path
import hashlib
import json
import shutil

B = Path(__file__).resolve().parent.parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
inputs = json.loads((B / 'data/input_manifest.json').read_text())
project = Path(inputs['godot_project'])
dest = project / '场景/机库开场3D'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert all(Path(p).is_file() and sha(Path(p)) == h for p, h in inputs['sha256'].items())
result = json.loads((B / 'data/godot_validation.json').read_text())
preserved = json.loads((B / 'data/preservation_validation.json').read_text())
assert not result['failures'] and not preserved['changed'] and not preserved['missing_imported_source_names']
for log in ['validation.log', 'import_final.log']:
    text = (B / 'logs' / log).read_text()
    assert 'SCRIPT ERROR' not in text and 'ERROR:' not in text
shutil.copy2(dest / 'README.md', B / 'reports/README.md')
shutil.copy2(dest / 'data/v06_reference.json', B / 'data/v06_reference.json')
shutil.copy2(dest / 'art/Red_Horizon_ARES07_v06_gameplay.glb.import', B / 'exports/Red_Horizon_ARES07_v06_gameplay.glb.import')
if (dest / 'hangar_intro_3d.gd.uid').is_file():
    shutil.copy2(dest / 'hangar_intro_3d.gd.uid', B / 'scripts/hangar_intro_3d.gd.uid')
backup = B / 'models/Red_Horizon_ARES07_Aircraft_v06_gameplay.blend1'
if backup.exists():
    shutil.move(str(backup), str(B / 'backups/gameplay_previous_revision.blend1'))
files = {str(p.relative_to(project)): sha(p) for p in dest.rglob('*') if p.is_file()}
(B / 'data/delivery_manifest.json').write_text(json.dumps({'stage': 1, 'status': 'complete_awaiting_continue', 'godot_project': str(project), 'installed_files_sha256': files}, ensure_ascii=False, indent=2) + '\n')
registry_path = ROOT / 'docs/run_registry.json'
registry = json.loads(registry_path.read_text())
registry['runs'][B.name] = {
    'title': 'v06 独立 3D 机库开场：第一阶段基础',
    'status': 'stage1_complete', 'version': 'v01',
    'source_runs': ['2026-09-07_2223_airframe_shape_v06'],
    'primary_outputs': ['reports/stage1_delivery.md', 'models/Red_Horizon_ARES07_Aircraft_v06_gameplay.blend', 'exports/Red_Horizon_ARES07_v06_gameplay.glb', 'scripts/hangar_intro_3d.tscn'],
    'tags': ['godot', 'v06', 'hangar_intro', 'stage1', 'isolated_3d', 'awaiting_continue']}
registry['current']['hangar_intro'] = B.name
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n')
link = ROOT / 'current/hangar_intro'
if link.is_symlink():
    link.unlink()
link.symlink_to(Path('..') / B.relative_to(ROOT))
print('Stage 1 verified, registered, and paused at the requested boundary.')
