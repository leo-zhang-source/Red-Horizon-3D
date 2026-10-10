from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
reg=json.loads((R/'data/build_registration.json').read_text());mismatches=[q['path'] for q in reg['task']['inputs'] if sha(ROOT/q['path'])!=q['sha256']];assert not mismatches,mismatches
assert not (R/'workfiles/candidate_final.blend').exists();assert not (R/'data/compiled_mesh.json').exists()
excluded={'data/fixed_handoff.json','logs/09_freeze_failure.log','logs/10_verify_failure.log'};files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(R.rglob('*')) if p.is_file() and str(p.relative_to(R)) not in excluded and '__pycache__' not in p.parts and p.name!='.DS_Store'];inputs=json.loads((R/'data/inputs.json').read_text());extra=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json';inputs.append({'path':str(extra.relative_to(ROOT)),'sha256':sha(extra)})
d={'task':'P11_SHIELD_FINAL_CORRECTION','status':'FAILED final compiler attempt before model mutation; no candidate','files':files,'inputs':inputs,'candidate':None,'compiled_mesh':None,'new_model_commands':1,'remaining_automatic_geometry_corrections':0,'registered_build_input_hash_mismatches':mismatches,'primary_reports':['reports/FAILURE_HANDOFF.md','data/state.json','data/failure_diagnosis.json','data/original_plane_diagnosis.json','logs/05_build_final.log'],'never_executed':['scripts/extract_candidate_check.py','scripts/check_actual_geometry.py','scripts/render_candidate.py'],'excluded_self_references_or_active_logs':sorted(excluded),'next_action':'P/C read-only failure review; P reports A; no compiler rerun, model correction or rendering authorized by this handoff'};p=R/'data/fixed_handoff.json';p.write_text(json.dumps(d,indent=2));print(json.dumps({'sha256':sha(p),'files':len(files),'inputs':len(inputs),'references':len(files)+len(inputs),'candidate':None},indent=2))
