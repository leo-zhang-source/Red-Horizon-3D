from pathlib import Path
import json,hashlib
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];c=json.loads((R/'config/blender_workflow_control.json').read_text());assert c['project_phase']=='user_paused';assert c['bounded_trial']['active'] is False and c['bounded_trial']['allowed_task_ids']==[]
refs=json.loads((P/'data/fixed_evidence.json').read_text())['files']
for q in refs:
 h=hashlib.sha256()
 with (R/q['path']).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==q['sha256'],q['path']
assert not (R/'outputs/art/assets/mantis_lux/2026-10-09_0053_carrier06_context_trial_v58/data/check_started.json').exists()
for n in ['full_core','carrier06_top','carrier06_low']:assert (P/'reports'/('../../../../art/assets/mantis_lux/2026-10-09_0053_carrier06_trial_v57/renders/preview/'+n+'.png')).is_file()
print(json.dumps({'fixed_existing_references':len(refs),'trial_disabled':True,'B58_context_check_not_run':True,'model_or_geometry_checks_run':False}))
