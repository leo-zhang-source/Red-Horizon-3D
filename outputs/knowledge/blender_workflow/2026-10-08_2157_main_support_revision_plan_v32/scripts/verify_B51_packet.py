from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2157_main_support_revision_proposal_v51'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=B/'data/fixed_handoff.json';assert sha(p)=='b5f2332260d7d8aa1000f6f8466220052c525f0f50aee4aa22ef550b71de48bb';d=json.loads(p.read_text());refs=d['files']+d['inputs'];assert len(refs)==59
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
changes=json.loads((B/'data/proposed_changes.json').read_text());assert len(changes['changes'])==5 and len(changes['unchanged']['body_ids'])==9
assert d['budgets']=={'model':0,'Blender':0,'production_numeric':0,'render':0,'correction_used':2,'remaining_reserved_not_authorized':1}
key=[x for x in refs if x['path'].endswith(('PROPOSAL.md','proposed_changes.json','side_plan.png','low_aft_plan.png','PLAN.md','SPEC.md','DIAGRAM_REVIEW.md')) and str(B.relative_to(ROOT)) in x['path']]
out={'packet':{'path':str(p.relative_to(ROOT)),'sha256':sha(p)},'verified_references':len(refs),'scope_decisions_pending':d['scope_decisions_pending'],'key_artifacts':key,'scope':'proposal completeness only; no geometry or design approval'};(P/'data/B51_packet_integrity.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
rp=ROOT/'docs/run_registry.json';reg=json.loads(rp.read_text());reg['runs'][B.name].update(status='pending_review',primary_outputs=d['main_artifacts']);rp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
