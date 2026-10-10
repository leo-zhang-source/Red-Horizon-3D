from pathlib import Path
import hashlib
import json
import shutil

B = Path(__file__).resolve().parent.parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
manifest = json.loads((B / 'data/input_manifest.json').read_text())
project = Path(manifest['godot_project'])
dest = project / '场景/机库开场3D'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name, expected in manifest['sha256'].items():
    if name not in manifest['allowed_edits']:
        assert Path(name).is_file() and sha(Path(name)) == expected, name
validation = json.loads((B / 'data/stage2_validation.json').read_text())
assert validation['checks'] == 23 and not validation['failures']
for name in ['validation.log', 'startup.log']:
    log = (B / 'logs' / name).read_text()
    assert 'SCRIPT ERROR' not in log and 'ERROR:' not in log
for name in ['hangar_intro_3d.gd', 'hangar_intro_3d.tscn', 'ground_player_3d.gd', 'ground_player_3d.tscn', 'boarding_interaction_3d.gd']:
    shutil.copy2(dest / name, B / 'scripts' / name)
    uid = dest / (name + '.uid')
    if uid.exists():
        shutil.copy2(uid, B / 'scripts' / uid.name)
shutil.copy2(dest / 'README.md', B / 'reports/README.md')
shutil.copy2(dest / 'data/stage2_layout.json', B / 'data/stage2_layout.json')
(B / 'data/collisions').mkdir(exist_ok=True)
for p in (dest / 'data/collisions').glob('*.res'):
    shutil.copy2(p, B / 'data/collisions' / p.name)
files = [p for p in dest.rglob('*') if p.is_file()]
(B / 'data/delivery_manifest.json').write_text(json.dumps({'stage': 2, 'status': 'complete_awaiting_continue', 'files_sha256': {str(p.relative_to(project)): sha(p) for p in files}}, ensure_ascii=False, indent=2) + '\n')
registry_path = ROOT / 'docs/run_registry.json'
registry = json.loads(registry_path.read_text())
registry['runs'][B.name] = {
    'title': 'v06 独立机库开场第二阶段：上楼与登机交互',
    'status': 'stage2_complete', 'version': 'v02',
    'source_runs': ['2026-09-09_2139_hangar_intro_stage1_v01'],
    'primary_outputs': ['reports/stage2_delivery.md', 'scripts/hangar_intro_3d.tscn', 'scripts/ground_player_3d.gd', 'scripts/boarding_interaction_3d.gd'],
    'tags': ['godot', 'v06', 'hangar_intro', 'stage2', 'boarding', 'collision', 'awaiting_continue']}
registry['current']['hangar_intro'] = B.name
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n')
link = ROOT / 'current/hangar_intro'
if link.is_symlink():
    link.unlink()
link.symlink_to(Path('..') / B.relative_to(ROOT))
print('Stage 2 packaged; 23 checks passed; protected inputs unchanged.')
