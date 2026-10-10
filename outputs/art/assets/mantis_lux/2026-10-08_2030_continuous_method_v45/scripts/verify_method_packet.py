"""SHA-only method handoff verification. No geometric or numerical production work."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
p=RUN/'data/fixed_handoff.json';d=json.loads(p.read_text());bad=[q['path'] for q in d['files']+d['inputs'] if sha(ROOT/q['path'])!=q['sha256']];r={'packet_sha256':sha(p),'files':len(d['files']),'inputs':len(d['inputs']),'mismatches':bad,'scope':'Static file integrity only, no production algorithms'}
with (RUN/'data/fixed_handoff_verification.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps(r,indent=2));assert not bad
