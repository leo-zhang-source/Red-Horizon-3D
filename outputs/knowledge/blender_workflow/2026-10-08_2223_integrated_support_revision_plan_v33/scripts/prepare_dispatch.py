from pathlib import Path
import json,hashlib,datetime
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());P=Path(__file__).resolve().parents[1];A=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2221_b51_design_return_v26';OLD=ROOT/'outputs/knowledge/blender_workflow/2026-10-08_2157_main_support_revision_plan_v32';B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2223_integrated_support_proposal_v52'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
refs=json.loads((OLD/'data/inputs.json').read_text())+json.loads((A/'data/inputs.json').read_text())
refs+=json.loads((OLD/'data/C2214_result_bindings.json').read_text())['C_refs']
for f in ['reports/DECISION.md','data/inputs.json','data/registry_metadata.json']:refs.append({'path':str((A/f).relative_to(ROOT)),'sha256':sha(A/f)})
refs=list({x['path']:x for x in refs}.values())
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
contract={'path':str((P/'reports/TASK_CONTRACT.md').relative_to(ROOT)),'sha256':sha(P/'reports/TASK_CONTRACT.md')};decision=next(x for x in refs if x['path']==str((A/'reports/DECISION.md').relative_to(ROOT)))
d={'assignment':'P33_INTEGRATED_SUPPORT_REVISION','B_thread_id':'01a11a48-c1a8-7c22-a651-aa3e545ca499','contract':contract,'A_decision':decision,'inputs':refs,'output_root':str(B.relative_to(ROOT)),'stage':'one_integrated_2D_proposal_only','budgets':{'model':0,'Blender':0,'production_numeric':0,'model_render':0,'correction_used':2,'remaining_reserved_not_authorized':1},'scope_ids':['B14.laser.fitted_plinth','B14.laser.foundation','B21.laser.support.yaw_bridge','B14.laser.yoke.-1','B14.laser.yoke.1'],'previous_B51_status':'design_rejected_and_preserved','old_pair_proofs':'95 invalid for new geometry; original ten licenses/references preserved; other136 conditional only'}
save(P/'data/inputs.json',refs);save(P/'data/dispatch.json',d);save(P/'data/state.json',dict(d,status='released_proposal_only',next='B fixed new proposal then P/C/A; no model before final explicit decision'))
B.mkdir(exist_ok=False);(B/'data').mkdir();save(B/'data/dispatch.json',d)
cfgp=ROOT/'config/blender_workflow_control.json';cfg=json.loads(cfgp.read_text());cfg['planning_assignments'][d['assignment']]={'status':'released_proposal_only','planner_thread_id':'01a11a3c-0039-74d2-bbd6-3ea560c215ce','B_thread_id':d['B_thread_id'],'project_phase':'blockout','operations':['planning'],'write_scope':'proposal_only','planning_contract':contract,'design_contract':decision,'module_ids':d['scope_ids'],'output_root':d['output_root'],'model_write_authorized':False,'new_model_attempt_budget':0,'P02_corrections_used_before':2,'P02_remaining_before':1,'not_released':['model','Blender','production_numeric','model_render','assembly','export','current','game']};cfg['approved_planning_contracts'].append(contract);save(cfgp,cfg)
rp=ROOT/'docs/run_registry.json';reg=json.loads(rp.read_text());meta=json.loads((A/'data/registry_metadata.json').read_text());reg['runs'][A.name]=meta
reg['runs']['2026-10-08_2157_main_support_revision_proposal_v51']['status']='design_rejected';reg['runs'][OLD.name]['status']='complete'
for folder,title,version,outputs in [(P,'P33 low-shoulder integrated support revision plan','v33',['reports/TASK_CONTRACT.md','data/dispatch.json']),(B,'B52 integrated support revision proposal','v52',['data/dispatch.json'])]:reg['runs'][folder.name]={'title':title,'status':'in_progress','version':version,'source_runs':[A.name,'2026-10-08_2157_main_support_revision_proposal_v51','2026-10-08_2214_c_b51_support_proposal_review_v01'],'primary_outputs':outputs,'tags':['mantis_lux','main_mount','support','proposal_only']}
save(rp,reg)
s=json.loads((OLD/'data/state.json').read_text());s.update(status='complete_B51_design_rejected_by_A_no_model',A_final_decision=decision,successor_plan=str(P.relative_to(ROOT)),next='P33 one integrated B52 proposal, B51 preserved');save(OLD/'data/state.json',s)
p01=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/state.json';s=json.loads(p01.read_text());s.update(status='P33_B52_integrated_proposal_dispatched_C2221_resource_review_active',next_action='B52 fixed integrated proposal P/C/A; C2221 fixed B48 resource/clock review to A',updated_at=datetime.datetime.now(datetime.timezone.utc).isoformat());s['latest_local_status']['weapons']='A2221 formally rejected B51; P33/B52 one revised low-shoulder integrated proposal dispatched;5scope/95proof invalidation/air+area targets explicit; model0 used2/reserved1';s['latest_coordination']=dict(s['latest_local_status']);s['followup_plans'].append(str(P.relative_to(ROOT)));save(p01,s)
print(json.dumps({'inputs_verified':len(refs),'contract':contract,'A_decision':decision,'B_output':d['output_root'],'model':0},ensure_ascii=False))
