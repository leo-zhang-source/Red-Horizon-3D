"""File integrity only; never reruns geometry or poses."""
from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
p=RUN/'data/fixed_handoff.json';d=json.loads(p.read_text());bad=[q['path'] for q in d['files']+d['inputs'] if sha(ROOT/q['path'])!=q['sha256']];r={'packet_sha256':sha(p),'file_count':len(d['files']),'input_count':len(d['inputs']),'mismatches':bad,'scope':'File hashes only; no Blender/math production rerun'}
with (RUN/'data/fixed_handoff_verification.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps(r,indent=2));assert not bad
