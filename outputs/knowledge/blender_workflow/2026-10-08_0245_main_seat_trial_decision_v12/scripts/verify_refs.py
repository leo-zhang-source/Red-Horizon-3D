from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parents[1];root=next(p for p in r.parents if (p/'AGENTS.md').is_file())
for a in json.loads((r/'data/inputs.json').read_text()):assert hashlib.sha256((root/a['path']).read_bytes()).hexdigest()==a['sha256'],a['path']
print('Five decision references match; no model operations.')
