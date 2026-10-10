"""Verify planning artifacts and protected runtime files; does not run Godot."""
from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
RUN = Path(__file__).resolve().parent.parent
manifest = json.loads((RUN / 'data/input_manifest.json').read_text())
changed = []
for entry in manifest['protected_files']:
    path = Path(entry['path'])
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
        changed.append(str(path))
reports = ['01_给你看的大白话计划.md', '02_执行步骤与资金流程计划.md']
registry = json.loads((ROOT / 'docs/run_registry.json').read_text())
checks = {
    'two_nonempty_plans': all((RUN / 'reports' / n).is_file() and (RUN / 'reports' / n).stat().st_size > 100 for n in reports),
    'protected_runtime_files_unchanged': not changed,
    'new_scene_not_created': not (ROOT / 'godot_project/场景/传统弹幕测试').exists(),
    'registered_as_pending_review': registry['runs'][RUN.name]['status'] == 'plan_pending_review',
    'current_combat_unchanged': registry['current']['frontal_combat'] == '2026-09-15_1546_arc_dogfight_v03',
}
result = {'scope': 'document_delivery_only', 'checks': checks, 'protected_file_count': len(manifest['protected_files']), 'changed_files': changed, 'gameplay_tested': False}
(RUN / 'data/delivery_check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if all(checks.values()) else 1)
