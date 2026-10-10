from pathlib import Path
import json,hashlib,datetime
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1]
C=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2146_c_neutral_preflight_independent_review_v01';B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2157_main_support_revision_proposal_v51'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
p31=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2124_main_visual_diagnostic_plan_v31';refs=json.loads((p31/'data/inputs.json').read_text());ab=json.loads((p31/'data/A_C_visual_result_bindings.json').read_text());refs.extend(ab[k] for k in ['A_feedback','C_report','C_audit'])
known=[('reports/INDEPENDENT_NEUTRAL_REVIEW.md','2a45e1d4bb55e3ada3173eef49db7638296d1a45769b2b3cf2376438a0b3fbc7'),('data/independent_comparison.json','2ce91c0bd07e53723f17e5c0cbe3e8b63d6bd083a9920f24a25b39cc6d06f390'),('data/registry_metadata.json','b07cc147b78847ab76a3951790412928c15ea80d90a0f1191f6c39916a7c75c0')]
for n,h in known:refs.append({'path':str((C/n).relative_to(ROOT)),'sha256':h})
extra=['outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/actual_geometry_r3.json','outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json','outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/internal_joint_scope.json','outputs/art/assets/mantis_lux/2026-10-08_2122_main_neutral_preflight_v49/data/fixed_handoff.json','outputs/art/assets/mantis_lux/2026-10-08_2124_main_visual_diagnostic_v50/data/fixed_handoff.json']
extra+=['outputs/art/assets/mantis_lux/2026-10-08_2124_main_visual_diagnostic_v50/renders/preview/'+n+'.png' for n in ['main_side','low_aft','context']]
extra += [str((C/'data'/n).relative_to(ROOT)) for n in ['independent_result.json','independent_supervisor_result_r2.json','license_frame_check.json']]
for n in extra:refs.append({'path':n,'sha256':sha(ROOT/n)})
for ref in refs:assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
contract=P/'reports/TASK_CONTRACT.md';text=contract.read_text().replace('三根物理轴/三挂点','三原根、原物理轴和三挂点');contract.write_text(text)
binding={'path':str(contract.relative_to(ROOT)),'sha256':sha(contract)};save(P/'data/inputs.json',refs)
d={'assignment':'P32_MAIN_SUPPORT_REVISION_PROPOSAL','contract':binding,'inputs':refs,'B_thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','output_root':str(B.relative_to(ROOT)),'budgets':{'model':0,'Blender':0,'production_numeric':0,'render':0,'correction_used':2,'remaining_reserved_not_authorized':1},'stage':'one_combined_support_proposal'};save(P/'data/dispatch.json',d);save(P/'data/state.json',dict(d,status='proposal_dispatched_no_model_authorized',next='B fixed combined proposal then P completeness/C technical consistency/A design-budget decision'))
B.mkdir(exist_ok=False);(B/'data').mkdir();save(B/'data/dispatch.json',d)
cfgp=ROOT/'config/blender_workflow_control.json';cfg=json.loads(cfgp.read_text());a={'status':'released_proposal_only','planner_thread_id':'01a11a3c-0039-74d2-bbd6-3ea560c215ce','B_thread_id':d['B_thread_id'],'project_phase':'blockout','operations':['planning'],'write_scope':'proposal_only','planning_contract':binding,'design_contract':ab['A_feedback'],'output_root':d['output_root'],'source_candidate':next(x for x in refs if x['path'].endswith('main_mount_correction2.blend')),'model_write_authorized':False,'new_model_attempt_budget':0,'P02_corrections_used_before':2,'P02_remaining_before':1,'not_released':['model','Blender','render','production_numeric','assembly','export','current','game'],'C_visual':ab['C_report'],'C_neutral':next(x for x in refs if x['path'].endswith('INDEPENDENT_NEUTRAL_REVIEW.md'))};cfg['planning_assignments'][d['assignment']]=a;cfg['approved_planning_contracts'].append(binding);save(cfgp,cfg)
regp=ROOT/'docs/run_registry.json';reg=json.loads(regp.read_text());meta=json.loads((C/'data/registry_metadata.json').read_text());rid=meta.pop('run_id');reg['runs'][rid]=meta
for folder,title,outputs in [(P,'P32 combined main support revision proposal plan',['reports/TASK_CONTRACT.md','data/dispatch.json']),(B,'B51 combined main support revision proposal',['data/dispatch.json'])]:reg['runs'][folder.name]={'title':title,'status':'in_progress','version':'v32' if folder==P else 'v51','source_runs':[C.name,'2026-10-08_2135_main_mount_visual_return_v25','2026-10-08_2136_c_main_visual_diagnostic_review_v01'],'primary_outputs':outputs,'tags':['mantis_lux','main_mount','support','proposal_only']}
save(regp,reg)
print(json.dumps({'bound_inputs':len(refs),'contract':binding,'C_status':'complete_scoped','output_root':d['output_root'],'model_budget':0},ensure_ascii=False))
