"""SHA-only packet verification. No Blender/geometry execution."""
from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(1048576),b''): h.update(c)
    return h.hexdigest()
p=RUN/'data/fixed_handoff.json';d=json.loads(p.read_text())
refs=d['files']+d['inputs']+d['runtime_inputs']
bad=[q['path'] for q in refs if sha(ROOT/q['path'])!=q['sha256']]
r={'packet_sha256':sha(p),'files':len(d['files']),'inputs':len(d['inputs']),'runtime_inputs':len(d['runtime_inputs']),
   'mismatches':bad,'scope':'Only static SHA integrity; no accuracy/geometry/visual/C proof'}
with (RUN/'data/fixed_packet_check.json').open('x') as f: json.dump(r,f,indent=2)
print(json.dumps(r,indent=2));assert not bad
