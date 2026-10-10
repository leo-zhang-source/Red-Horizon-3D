"""Metadata packaging only; no Blender/render/model changes."""
from pathlib import Path
import hashlib,json,struct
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
q=read(RUN/'data/registration_preview.json');r=read(RUN/'data/render_result.json');s=read(RUN/'data/supervisor_result.json')
assert r['completed'] and s['completed'] and r['full_snapshot_unchanged'] and r['extended_unchanged'] and s['inputs_unchanged']
images=[]
for x in r['views']:
    p=ROOT/x['path'];h=p.read_bytes()[:24];assert h[:8]==b'\x89PNG\r\n\x1a\n';dimensions=list(struct.unpack('>II',h[16:24]));assert dimensions==[1200,825]
    assert sha(p)==x['sha256'];images.append({**ref(p),'dimensions':dimensions,'view':x['id'],'B_actually_viewed':True,'label':'Frozen candidate diagnostic; continuous/internal checks incomplete; not accepted'})
write('image_manifest.json',images)
write('state_render_complete.json',{'assignment':'P31_MAIN_VISUAL_DIAGNOSTIC','role':'B_WEAPONS','status':'diagnostic_render_complete_visual_concerns_pending_C_A','candidate':q['candidate'],'Blender_runs':1,'views_rendered':3,'views_actually_opened_by_B':3,'model_writes':0,'root_setters':0,'model_saves':0,'P02_used':2,'reserved_not_authorized':1,'program_protection':'passed','B_visual':'silhouette concerns and dark interface readability; not accepted','C_review':'pending','A_review':'pending','user_acceptance':'not_claimed','next':'P sends fixed images and B findings to C/A. No retry or model change.'})
write('registry_update.json',{'run_id':RUN.name,'title':'B weapons P31 frozen B38 original-light three-view diagnostic','status':'pending_review','source_runs':['2026-10-08_1821_main_mount_correction2_v38'],'main_artifacts':['reports/PREVIEW_INDEX.md','reports/VISUAL_REVIEW.md','renders/preview/main_side.png','renders/preview/low_aft.png','renders/preview/context.png','data/fixed_handoff.json'],'tags':['mantis_lux','B_WEAPONS','P31','visual_diagnostic','model0','not_accepted'],'note':'B actual image review found disk/wedge appearance and dark support detail; C/A pending. No model save or correction3.'})
inputs=q['task']['inputs']
for x in inputs+q['runtime_inputs']:assert sha(ROOT/x['path'])==x['sha256'],x['path']
excluded={'data/fixed_handoff.json','data/fixed_packet_check.json','logs/04_freeze_preview.log','logs/05_verify_preview.log'}
files=[ref(p) for p in sorted(RUN.rglob('*')) if p.is_file() and str(p.relative_to(RUN)) not in excluded and p.name!='.DS_Store' and '__pycache__' not in p.parts and p.suffix!='.pyc']
write('fixed_handoff.json',{'schema_version':1,'role':'B_WEAPONS','assignment':'P31_MAIN_VISUAL_DIAGNOSTIC','candidate':q['candidate'],'contract':q['task']['planning_contract'],'files':files,'inputs':inputs,'runtime_inputs':q['runtime_inputs'],'excluded_self_reference_metadata':sorted(excluded),'current_report':'reports/VISUAL_REVIEW.md','current_state':'data/state_render_complete.json','status':'diagnostic_complete_visual_concerns_pending_C_A','budget_used':{'Blender':1,'views':3,'model':0,'root_setters':0},'limits':'Diagnostic only; no geometry/continuous/internal or model acceptance'})
print(json.dumps({'packet':ref(RUN/'data/fixed_handoff.json'),'files':len(files),'inputs':len(inputs),'runtime_inputs':2},indent=2))
