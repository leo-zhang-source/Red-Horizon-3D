from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
p=RUN/'data/fixed_handoff.json';d=json.loads(p.read_text());bad=[x['path'] for x in d['files']+d['inputs']+d['runtime_inputs'] if sha(ROOT/x['path'])!=x['sha256']]
r={'packet_sha256':sha(p),'files':len(d['files']),'inputs':len(d['inputs']),'runtime_inputs':len(d['runtime_inputs']),'mismatches':bad,'scope':'Static integrity only; not new geometry or C approval'}
with (RUN/'data/fixed_packet_check.json').open('x') as f:json.dump(r,f,indent=2)
print(json.dumps(r,indent=2));assert not bad
