from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=R/'data/fixed_handoff.json';d=json.loads(p.read_text());refs=d['files']+d['inputs'];bad=[q['path'] for q in refs if sha(ROOT/q['path'])!=q['sha256']];assert not bad,bad;assert not (R/'workfiles/candidate_final.blend').exists();assert not (R/'data/compiled_mesh.json').exists();print(json.dumps({'fixed_handoff_sha256':sha(p),'files':len(d['files']),'inputs':len(d['inputs']),'verified_references':len(refs),'mismatches':bad,'candidate_exists':False},indent=2))
