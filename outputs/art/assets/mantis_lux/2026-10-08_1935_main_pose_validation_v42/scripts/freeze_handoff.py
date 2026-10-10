"""Metadata-only freeze after exactly one registered pose validation."""
from pathlib import Path
import hashlib,json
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
r=read('pose_result.json');request=read('registration_pose.json');restore=read('restoration.json');state=read('state.json')
state.update(status='fixed_readonly_pose_validation_pass_C_review_pending',readonly_attempts_used=1,actual_checks='117poses;2574mesh and351root comparisons pass original1e-4; no physical acceptance',candidate_unchanged=restore['candidate_same'],temporary_restore=restore['snapshot_equal'],model_saved=False,next='P fixed-packet verification then C independent review; no remaining8checks/render without new registration')
(RUN/'data/state.json').write_text(json.dumps(state,indent=2))
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P23 same-candidate readonly local pose validation','status':state['status'],'source_run':'2026-10-08_1821_main_mount_correction2_v38','main_artifacts':['reports/HANDOFF.md','reports/METHOD.md','data/fixed_handoff.json','data/pose_result.json','data/pose_index.json','data/restoration.json'],'tags':['mantis_lux','B_WEAPONS','P23','readonly_pose','C_review_pending'],'note':'P serial registration only; one method/one execution, model0,117poses pass; old100fail reproduced; physical8stages/render not run'})
for q in request['task']['inputs']:
 assert sha(ROOT/q['path'])==q['sha256'],q['path']
for q in read('pose_index.json'):
 assert sha(ROOT/q['path'])==q['sha256'],q['path']
assert sha(ROOT/request['candidate']['path'])==request['candidate']['sha256']
excluded={'data/fixed_handoff.json','data/fixed_handoff_verification.json','logs/05_freeze_handoff.log','logs/06_verify_handoff.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and '__pycache__' not in p.parts and p.name!='.DS_Store' and p.suffix!='.pyc']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':state['assignment'],'status':state['status'],'candidate':request['candidate'],'registration':ref(RUN/'data/registration_pose.json'),'inputs':request['task']['inputs'],'files':files,'excluded_self_reference_metadata':sorted(excluded),'limits':'Pose method only; all physical8stages/render/C/A/user acceptance not completed'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(request['task']['inputs'])},indent=2))
