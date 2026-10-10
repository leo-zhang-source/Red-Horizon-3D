from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
BATCH = Path(__file__).resolve().parents[1]
p = BATCH / 'data/fixed_handoff.json'
packet = json.loads(p.read_text())
refs = packet['files'] + packet['inputs']
for ref in refs:
    assert hashlib.sha256((ROOT / ref['path']).read_bytes()).hexdigest() == ref['sha256'], ref['path']
print(json.dumps({'verified_references':len(refs),'packet_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'numeric':0,'model':0,'blender':0,'render':0}))
