from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
excluded={'data/fixed_handoff.json','logs/09_freeze_handoff.log','logs/10_verify_handoff.log'}
files=[{'path':str(p.relative_to(ROOT)),'sha256':h(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in excluded and '.DS_Store' not in p.name and '__pycache__' not in p.parts]
inputs=json.loads((R/'data/inputs.json').read_text());assert all(h(ROOT/v['path'])==v['sha256'] for v in inputs.values())
r2=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20/data/fixed_handoff_r2.json'
o={'role':'B_SURFACE','task':'P04_SHIELD_SOURCE_PROBE','status':'read_only_measurement_complete_method_conflict_pending_C_P','model_created_or_modified':False,'C_acceptance':False,'new_model_attempts':0,'remaining_v20_geometric_corrections':1,'main_report':str((R/'reports/METHOD_PROPOSAL.md').relative_to(ROOT)),'source_bindings':inputs,'v20_metadata_revision':{'path':str(r2.relative_to(ROOT)),'sha256':h(r2)},'files':files,'excluded_self_and_future_logs':sorted(excluded),'helper_note':'precision_and_report_final.py only corrects markdown table formatting for reproducibility; final table formatting was applied as a text edit after log08; helper not executed.'}
(R/'data/fixed_handoff.json').write_text(json.dumps(o,indent=2));print(json.dumps({'files':len(files),'handoff_sha256':h(R/'data/fixed_handoff.json'),'inputs_unchanged':True,'status':o['status']}))
