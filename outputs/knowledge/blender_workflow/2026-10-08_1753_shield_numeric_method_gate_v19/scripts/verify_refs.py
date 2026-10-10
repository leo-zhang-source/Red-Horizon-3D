from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
for a in json.loads((p/'data/inputs.json').read_text()):assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256']
print('C method report hash verified. One numerical task only; zero model attempts.')
