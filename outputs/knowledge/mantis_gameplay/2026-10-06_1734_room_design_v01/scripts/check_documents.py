"""Check the recorded design package, not gameplay or scene geometry."""
from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
BATCH = Path(__file__).resolve().parent.parent
sources = json.loads((BATCH / 'data/sources.json').read_text())
checks = []
for source in sources:
    h = hashlib.sha256()
    with (ROOT / source['path']).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    checks.append({'name': source['path'], 'passed': h.hexdigest() == source['sha256']})
document = (BATCH / 'reports/ROOM_DESIGN.md').read_text()
architecture = json.loads((ROOT / sources[1]['path']).read_text())
for room in architecture['rooms']:
    checks.append({'name': 'room_section_' + room['id'], 'passed': '### ' + room['id'] + ' ' in document})
checks.append({'name': 'lower_route_is_optional', 'passed': '没有破坏任务、必需物品或主线开门条件' in document})
result = {'scope': 'Document coverage and four source hashes only; no runtime/scene tests', 'passed': all(c['passed'] for c in checks), 'checks': checks}
(BATCH / 'data/verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if result['passed'] else 1)
