from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
exclude={'data/fixed_handoff.json','logs/19_freeze_handoff.log','logs/20_verify_handoff.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in exclude and '__pycache__' not in p.parts and p.name!='.DS_Store']
refs=json.loads((R/'data/inputs.json').read_text());out={'task':'P08_SHIELD_LOCAL_BRIDGE_PROPOSAL','status':'frozen readonly numerical proposal; model not authorized','authority':['reports/PROPOSAL.md','reports/IMPLEMENTATION_PLAN.md','data/bridge_proposal_v3.json','data/updated_proposal_final_v3.json','data/bridge_check_v3.json','data/metrics_sections_v3.json','data/float32_audit.json','data/gap_inventory_check_v3.json','data/final_validation.json','data/state.json','data/scene_manifest.json','previews/final/plan_before_after.png','previews/final/transverse_sections.png','previews/final/full_length_section.png'],'history':'all other proposal versions/working aliases are superseded; failed evidence retained','files':files,'inputs':refs,'excluded_self_referential_or_unfinished_logs':sorted(exclude),'new_model_attempts':0,'remaining_final_correction':1}
p=R/'data/fixed_handoff.json';p.write_text(json.dumps(out,indent=2));print(json.dumps({'sha256':sha(p),'files':len(files),'inputs':len(refs),'total_references':len(files)+len(refs)},indent=2))
