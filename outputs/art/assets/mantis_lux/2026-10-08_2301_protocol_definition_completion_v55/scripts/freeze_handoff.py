"""Fixed B55 proposal package; no referenced geometry traversal."""
from pathlib import Path
import json,hashlib,sys
B=Path(__file__).resolve().parents[1];ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for v in iter(lambda:f.read(1048576),b''):h.update(v)
 return h.hexdigest()
target=B/'data/fixed_handoff.json';assert not target.exists()
a=json.loads((B/'data/static_audit.json').read_text());refs=a['fixed_refs']+a['source_refs']
refs.append(dict(path=sys.executable,sha256=sha(Path(sys.executable)),absolute=True))
unique={}
for r in refs:
 p=Path(r['path']) if r.get('absolute') else ROOT/r['path'];assert sha(p)==r['sha256'],r['path']
 if r['path'] in unique:assert unique[r['path']]['sha256']==r['sha256']
 unique[r['path']]=r
excluded={'data/fixed_handoff.json','logs/04_freeze_handoff.log','logs/04_child.log','data/04_resource.json',
 'logs/05_verify_handoff.log','logs/05_child.log','data/05_resource.json'}
files=[]
for p in sorted(B.rglob('*')):
 if not p.is_file() or p.suffix=='.pyc' or '__pycache__' in p.parts or str(p.relative_to(B)) in excluded:continue
 files.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size))
packet=dict(task='P36_PROTOCOL_DEFINITION_COMPLETION',status='fixed_definitions_pending_P_C',files=files,external_inputs=sorted(unique.values(),key=lambda r:r['path']),
 exclusions=sorted(excluded-{'data/fixed_handoff.json'}),tables=66,emit_sites=79,pair_calls=6,literal_passed=99,
 production_numeric=0,model=0,Blender=0,render=0,old_B48_used=1,old_B41_used=1,
 future_implementation='explicitly incomplete',future_capacity='unknown',next_action='P integrity -> C definition review; no production permission')
target.write_text(json.dumps(packet,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(fixed_handoff_sha256=sha(target),files=len(files),external_inputs=len(unique),unique_references=len(files)+len(unique),production_numeric=0)))
