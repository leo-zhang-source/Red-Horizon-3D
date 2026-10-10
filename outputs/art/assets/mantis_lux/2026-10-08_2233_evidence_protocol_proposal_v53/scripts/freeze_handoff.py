"""Freeze this proposal and declared read-only references; no production traversal."""
from pathlib import Path
import hashlib, json, sys
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for v in iter(lambda:f.read(1048576),b''):h.update(v)
    return h.hexdigest()
target=B/'data/fixed_handoff.json';assert not target.exists()
audit=json.loads((B/'data/static_audit.json').read_text())
refs=audit['refs']+audit['inspected_source_refs']
refs.append(dict(path=sys.executable,sha256=sha(Path(sys.executable)),absolute=True))
seen={}
for r in refs:
    path=Path(r['path']) if r.get('absolute') else ROOT/r['path']
    assert path.is_file() and sha(path)==r['sha256'],r['path']
    if r['path'] in seen:assert seen[r['path']]['sha256']==r['sha256']
    seen[r['path']]=r
excluded={'data/fixed_handoff.json','logs/05_freeze_handoff.log','logs/05_child.log','data/05_resource.json',
          'logs/06_verify_handoff.log','logs/06_child.log','data/06_resource.json'}
files=[]
for p in sorted(B.rglob('*')):
    if not p.is_file() or p.suffix=='.pyc' or '__pycache__' in p.parts:continue
    relative=str(p.relative_to(B))
    if relative in excluded:continue
    files.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size))
assert len(audit['tables'])==66
assert json.loads((B/'data/synthetic_results.json').read_text())['passed']==69
assert sum(p.stat().st_size for p in (B/'data/synthetic').rglob('*') if p.is_file())<=64*1024**2
packet=dict(task='P34_EVIDENCE_PROTOCOL_REVISION',status='fixed_proposal_pending_P_C_A',files=files,
    external_inputs=sorted(seen.values(),key=lambda r:r['path']),
    excluded_post_freeze_observations=sorted(excluded-{'data/fixed_handoff.json'}),
    production_numeric=0,model=0,Blender=0,render=0,prior_B48_used=1,prior_B41_used=1,
    synthetic_passed=69,synthetic_attempts=2,logical_tables=66,
    future_production_authorized=False,geometry_completion='unknown',
    scope='proposal/static/synthetic only; no geometry or production runner',
    next_action='P integrity -> C inspectability -> A scope decision')
target.write_text(json.dumps(packet,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(fixed_handoff_sha256=sha(target),files=len(files),external_inputs=len(seen),
                     unique_references=len(files)+len(seen),production_numeric=0)))
