"""Metadata-only fixed failure delivery. No geometry, Blender or numeric checks."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def read(p): return json.loads(p.read_text())
def write(p,d):
 with p.open('x') as f: json.dump(d,f,indent=2,ensure_ascii=False)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
d=read(RUN/'data/dispatch.json');m=read(ROOT/d['module_manifest']['path']);s=read(RUN/'data/reopened_snapshot_r3.json');build=read(RUN/'data/build_result.json')
owned=m['roots']+m['support_geometry_ids']+m['body_rigid_only_ids']
manifest={'schema_version':1,'status':'failed_candidate_metadata_from_existing_R3_only','candidate':{'path':build['candidate'],'sha256':build['sha256']},'planning_manifest':d['module_manifest'],'actual_snapshot':ref(RUN/'data/reopened_snapshot_r3.json'),'owned_objects':{n:s['objects'][n] for n in owned},'protected_object_ids':m['protected_non_target_ids'],'protected_record_source':ref(RUN/'data/reopened_snapshot_r3.json'),'assembly':'not_authorized; no writes outside isolated candidate','interfaces':'P19 manifest/contract and B34 fixed parameters; actual full interfaces not checked','constraints':'Preserve1913 non-target records, original presentation and all materials; see R3 report','dependencies':d['inputs'],'visual_review':'not_run'}
write(RUN/'data/scene_manifest.json',manifest)
state=read(RUN/'data/state.json');state.update(method_stage='M5 actual candidate check stopped; metadata handoff only',status='fixed_failed_candidate_motion_gate_C_review_pending',numeric_joint_unresolved='0 static classified; actual overall motion failed and interfaces incomplete',last_accepted_version_in_this_batch=None,source_is_accepted_checkpoint=False,actual_model_checks='R3 86pass;13support self passed;117poses100comparisons failed;remaining8stages not_run',handoff=str((RUN/'reports/FAILURE_HANDOFF.md').relative_to(ROOT)),scene_manifest=str((RUN/'data/scene_manifest.json').relative_to(ROOT)),attempt_budget={'P02_used':2,'reserved_not_authorized':1,'B38_builds':1,'automatic_rebuilds':0},next_action='P receives fixed packet; C independent judgment; A if necessary. No further B execution without dispatch.',numeric_failure_log=str((RUN/'logs/23_registered_numeric_schema2.log').relative_to(ROOT)),prior_output_failure_log=str((RUN/'logs/numeric_01_check_motion_actual.log').relative_to(ROOT)),running_processes=0)
(RUN/'data/state.json').write_text(json.dumps(state,indent=2,ensure_ascii=False))
write(RUN/'data/registry_update.json',{'run_id':RUN.name,'title':'B weapons P19 correction2 actual candidate failed motion representation check','status':'fixed_failed_candidate_motion_gate_C_review_pending','source_run':'2026-10-08_0201_main_seat_repair_v24','main_artifacts':['reports/FAILURE_HANDOFF.md','data/fixed_handoff.json','workfiles/main_mount_correction2.blend','data/motion_internal_actual_schema2.json','data/state.json'],'tags':['mantis_lux','B_WEAPONS','P19','correction2','failed_candidate','C_review_pending'],'note':'P serial registration only.86 reopen checks/13 support self checks pass;100 motion comparisons fail;remaining8 checks/render not run;correction3 not authorized.'})
inputs={}
def walk(x):
 if isinstance(x,dict):
  if isinstance(x.get('path'),str) and isinstance(x.get('sha256'),str):
   p=Path(x['path']);p=p if p.is_absolute() else ROOT/p
   if p.is_file():
    key=str(p.relative_to(ROOT));old=inputs.get(key)
    if old is not None and old!=x['sha256']:raise RuntimeError('Conflicting registered SHA '+key)
    inputs[key]=x['sha256']
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(d)
for p in sorted((RUN/'data').glob('registration*.json')):walk(read(p))
for name,expected in inputs.items():
 actual=sha(ROOT/name)
 if actual!=expected:raise RuntimeError('Input SHA changed: '+name)
if sha(ROOT/build['candidate'])!=build['sha256']:raise RuntimeError('Candidate changed')
excluded={'data/fixed_handoff.json','data/fixed_handoff_verification.json','logs/24_freeze_failure_handoff.log','logs/25_verify_fixed_handoff.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and '__pycache__' not in p.parts and p.name!='.DS_Store' and p.suffix!='.pyc']
packet={'schema_version':1,'role':'B_WEAPONS','assignment':d['assignment'],'status':state['status'],'candidate':manifest['candidate'],'inputs':[{'path':p,'sha256':h} for p,h in sorted(inputs.items())],'files':files,'excluded_self_referential_metadata':sorted(excluded),'excluded_cache_names':['__pycache__','.pyc','.DS_Store'],'freeze_scope':'File hashes only; no new geometry/math/Blender execution; all actual results retained','next_action':state['next_action']}
write(RUN/'data/fixed_handoff.json',packet)
print(json.dumps({'files':len(files),'inputs':len(inputs),'packet':ref(RUN/'data/fixed_handoff.json'),'candidate':manifest['candidate']},indent=2))
