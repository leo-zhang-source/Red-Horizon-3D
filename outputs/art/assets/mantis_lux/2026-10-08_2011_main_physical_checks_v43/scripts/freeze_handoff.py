"""Metadata-only freeze of completed first3 subchecks; no new geometry computation."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def read(n):return json.loads((RUN/'data'/n).read_text())
def write(n,d):
 with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
r=read('registration_front_checks_r3.json');s=read('state.json');s.update(status='fixed_first3_subchecks_pass_continuous_unknown_C_review_pending',production_runs=1,stage1='actual_exact_source_coverage_thickness_solid_stack_pass',stage2='actual_interface_area_subcheck73pass; full finite_contact/complement_pending',stage3='117actual_poses2574checks_external_surface_pass',next='P packet check then C independent review; continuous proof and remaining checks require separate P registration',candidate_unchanged=True,inputs_before_after={'count':365,'mismatches':0},render='not_run_not_registered')
(RUN/'data/state.json').write_text(json.dumps(s,indent=2))
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P24 actual source interface-area and sampled external front checks','status':s['status'],'source_run':'2026-10-08_1935_main_pose_validation_v42','main_artifacts':['reports/HANDOFF.md','reports/SPEC_R2.md','data/fixed_handoff.json','data/exact_source_coverage.json','data/interfaces.json','data/external_samples.json','data/input_integrity_r2.json'],'tags':['mantis_lux','B_WEAPONS','P24','first3_subchecks','continuous_unknown','C_review_pending'],'note':'P serial registration only.3front subchecks pass, actual interface AREA subset; full eight-stage/continuous/internal containment/entry/render not accepted. Model0.'})
for q in r['task']['inputs']:assert sha(ROOT/q['path'])==q['sha256'],q['path']
excluded={'data/fixed_handoff.json','data/fixed_handoff_verification.json','logs/05_freeze_handoff.log','logs/06_verify_handoff.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and '__pycache__' not in p.parts and p.name!='.DS_Store' and p.suffix!='.pyc']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':s['assignment'],'status':s['status'],'candidate':r['candidate'],'registration':ref(RUN/'data/registration_front_checks_r3.json'),'files':files,'inputs':r['task']['inputs'],'excluded_self_reference_metadata':sorted(excluded),'next':s['next'],'limits':'Only first3 registered subchecks; continuous real-Euler bound unknown, other geometry/render/reviews unperformed'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(r['task']['inputs'])},indent=2))
