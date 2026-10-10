from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
cp=ROOT/'config/blender_workflow_control.json';c=json.loads(cp.read_text());(R/'data/control_before_dispatch.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
contract={'path':str((R/'data/plan_release.json').relative_to(ROOT)),'sha256':sha(R/'data/plan_release.json')};brief=json.loads((R/'data/inputs.json').read_text())['design_brief']
rows=[('B_SURFACE','01a11a29-9f49-7192-bd0a-cb0fe370a73c','outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17'),('B_WEAPONS','01a11a48-c1a8-7c22-a651-aa3e545ca499','outputs/art/assets/mantis_lux/2026-10-07_2351_weapons_module_v15'),('B_CORE','01a11a48-c47c-7eb3-8021-e089b2447a10','outputs/art/assets/mantis_lux/2026-10-07_2351_core_module_v16')]
if contract not in c['approved_planning_contracts']:c['approved_planning_contracts'].append(contract)
co=json.loads((R/'data/coordination.json').read_text())
for key,thread,out in rows:
 if thread not in c['B_threads']:c['B_threads'].append(thread)
 c['planning_assignments']['P01_'+key+'_DIAG']={'status':'released','planner_thread_id':c['P_thread'],'B_thread_id':thread,'project_phase':'blockout','operations':['inspect','check'],'write_scope':'isolated_module','planning_contract':contract,'design_contract':brief,'module_ids':[o['id'] for o in json.loads((R/'data/module_ownership.json').read_text())['candidate_objects'][key]],'output_root':out,'stage':'fixed_R3_readonly_diagnosis_method_review','model_writes_released':False,'next_gate':'P reviews diagnosis and alternative method before localized production'}
 co[key]={'thread_id':thread,'status':'dispatched_diagnosis','assignment':'P01_'+key+'_DIAG','output_root':out}
co['planning_contract']=contract;co['control_writer']='P serialized task insertion; B/C send registration JSON';co['dispatch_time']=datetime.datetime.now(datetime.timezone.utc).isoformat();save(R/'data/coordination.json',co)
c['current_planning_ref']=str((R/'data/coordination.json').relative_to(ROOT));c['next_action']='Three B parallel fixed R3 diagnosis/method review; P releases localized module production from evidence; C reviews fixed outputs; assembly writer remains original B'
save(cp,c);print(json.dumps({'contract':contract,'assignments':list(c['planning_assignments'])},ensure_ascii=False))
