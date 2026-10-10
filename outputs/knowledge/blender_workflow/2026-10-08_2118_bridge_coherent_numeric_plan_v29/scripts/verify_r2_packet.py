from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=B/'data/final_handoff_r2.json';assert sha(p)=='e0e75555f270bfcde751a9c9f8066b88a0b4442b2d497c5586e7be1b6991103a';d=json.loads(p.read_text());refs=d['files']+d['inputs'];assert len(refs)==426
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
assert d['numeric_executions']==1 and d['numeric_budget_remaining']==0 and d['model_executions']==d['Blender_executions']==d['render_executions']==0
out={'packet':{'path':str(p.relative_to(ROOT)),'sha256':sha(p)},'verified_references':len(refs),'scope':'fixed resource-stop evidence only, not geometry validation','report':{'path':str((B/'reports/RESULT_R2.md').relative_to(ROOT)),'sha256':sha(B/'reports/RESULT_R2.md')}};(P/'data/R2_packet_integrity.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
rp=ROOT/'docs/run_registry.json';reg=json.loads(rp.read_text());reg['runs'][B.name].update(status='pending_review',primary_outputs=['reports/RESULT_R2.md','data/final_handoff_r2.json','data/result_integrity_r2.json']);rp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
