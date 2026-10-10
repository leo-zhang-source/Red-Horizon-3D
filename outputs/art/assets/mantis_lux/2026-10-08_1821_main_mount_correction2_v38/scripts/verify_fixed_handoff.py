"""Hash-only verification of fixed failure handoff; no model/math execution."""
from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
p=RUN/'data/fixed_handoff.json';d=json.loads(p.read_text());bad=[]
for q in d['files']+d['inputs']:
 f=ROOT/q['path']
 if not f.is_file() or sha(f)!=q['sha256']:bad.append(q['path'])
r={'packet_sha256':sha(p),'files_checked':len(d['files']),'inputs_checked':len(d['inputs']),'mismatches':bad,'scope':'SHA metadata only; no numerical or model rerun'}
with (RUN/'data/fixed_handoff_verification.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps(r,indent=2));assert not bad
