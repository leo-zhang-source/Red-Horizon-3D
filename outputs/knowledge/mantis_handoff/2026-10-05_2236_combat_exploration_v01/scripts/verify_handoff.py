from pathlib import Path
import json,hashlib,re
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
doc=RUN/'reports/HANDOFF.md'
t=doc.read_text()
paths=re.findall(r'\]\(<([^>]+)>\)',t)
assert len(paths)==10,len(paths)
sources=[]
for v in paths:
 p=Path(v);assert p.is_file(),v
 sources.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
assert sources[0]['sha256']=='525919bea994529babbf0fc84db4b0798f993985eb7ab19f33b1019dc6ff8b2d'
a=json.loads((ROOT/next(s['path'] for s in sources if s['path'].endswith('architecture.json'))).read_text())
assert len(a['rooms'])==9
for room in a['rooms']:assert room['id'] in t
(RUN/'data/sources.json').write_text(json.dumps(sources,indent=2))
(RUN/'data/verification.json').write_text(json.dumps({'passed':True,'links':len(paths),'rooms':len(a['rooms']),'model_hash_matches':True,'scope':'handoff source identity and file links; no new scene or gameplay validation'},indent=2))
print('PASS: 10 source links, 9 room IDs, exact model SHA-256; source files read-only.')
