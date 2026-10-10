"""Freeze existing registered attempt and authored report; no geometry execution."""
from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
    with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
q=read(RUN/'data/registration_neutral_r2.json');s=read(RUN/'data/supervisor_result.json');r=read(RUN/'data/neutral_result.json') if (RUN/'data/neutral_result.json').exists() else None
assert (RUN/'reports/NEUTRAL_RESULT.md').exists()
inputs=q['task']['inputs']
for x in inputs+q['runtime_inputs']:assert sha(ROOT/x['path'])==x['sha256'],x['path']
status='neutral_preflight_pass_pending_C' if s['qualification_passed'] else 'neutral_preflight_stopped_pending_C'
write('state_final.json',{'assignment':'P30_MAIN_NEUTRAL_PREFLIGHT','role':'B_WEAPONS','status':status,'candidate':q['candidate'],'registration':ref(RUN/'data/registration_neutral_r2.json'),'production_runs':1,'model_writes':0,'Blender_runs':0,'render_runs':0,'P02_used':2,'reserved_not_authorized':1,'result':ref(RUN/'data/neutral_result.json') if r else None,'first_failure':r['first_failure'] if r else 'see supervisor failure','C_review':'pending','visual_review':'Separate B50 diagnostic, A/C returned support appearance; no new visual claim','user_acceptance':'not_claimed','E1':'unknown','next':'P verifies fixed output and sends C; no retry, Mask volume, containment or model change'})
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P30 exact neutral representation and closed-component preflight','status':'pending_review','source_runs':['2026-10-08_2055_main_evidence_audit_v47','2026-10-08_1821_main_mount_correction2_v38'],'main_artifacts':['reports/NEUTRAL_RESULT.md','data/state_final.json','data/supervisor_result.json','data/fixed_handoff.json'],'tags':['mantis_lux','B_WEAPONS','P30','neutral_preflight','model0','continuous_unknown'],'note':status+'; single registered R2 attempt; no model/Blender/render/Mask/containment; P serial registry'})
excluded={'data/fixed_handoff.json','data/fixed_packet_check.json','logs/07_freeze_neutral.log','logs/08_verify_neutral.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and p.name!='.DS_Store' and '__pycache__' not in p.parts and p.suffix!='.pyc']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':'P30_MAIN_NEUTRAL_PREFLIGHT','candidate':q['candidate'],'contract':q['task']['planning_contract'],'files':files,'inputs':inputs,'runtime_inputs':q['runtime_inputs'],'excluded_self_reference_metadata':sorted(excluded),'current_report':'reports/NEUTRAL_RESULT.md','current_state':'data/state_final.json','status':status,'budget_used':{'production':1,'model':0,'Blender':0,'render':0},'limits':'Preflight only, not Mask/copper/containment/continuous/model/visual acceptance; C pending'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(inputs),'runtime_inputs':len(q['runtime_inputs'])},indent=2))
