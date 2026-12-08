from pathlib import Path
import sys,json,hashlib,datetime,copy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import resource_runtime as R
import journal_runtime as J
from blender_workflow_guard import preflight,command_hash
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
qpath=ROOT/'outputs/art/assets/mantis_lux/2026-10-11_0109_single_fin_root_v59/data/registration_initial.json';q=json.loads(qpath.read_text())
assert q['task_id']=='P53_B1_FIN_INITIAL' and q['commands_sha256']==[command_hash(q['argv'])]
for e in q['inputs']+[q['task_evidence']]:assert sha(ROOT/e['path'])==e['sha256'],e['path']
approval=json.loads((B/'data/entry_install_approval.json').read_text())
for name,expected in approval['source_hashes'].items():assert sha(ROOT/'tools'/name)==expected
control=ROOT/'config/blender_workflow_control.json';old=json.loads(control.read_text());assert sha(control)==json.loads((B/'data/before_resume.json').read_text())['control_sha256']
d=copy.deepcopy(old);now=datetime.datetime.now(datetime.timezone.utc);stop=now+datetime.timedelta(minutes=30)
resume=ref(ROOT/'outputs/knowledge/blender_workflow/2026-10-11_0056_modeling_resume_v01/data/resume_authorization.json');plan=ref(B/'reports/MODEL_TASK.md');design=ref(ROOT/'outputs/knowledge/blender_workflow/2026-10-11_0101_single_fin_design_brief_v01/reports/DESIGN_BRIEF.md')
refs=[ref(ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/reports/DESIGN_PROPOSAL.md'),ref(ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png')]
P='01a1246e-e8ba-7d52-a620-b696e15ade16';B1='01a12472-0a7a-71b0-98b8-393d3a141a61'
d.update(project_phase='blockout',current_role='P',A_thread='01a1246f-18bb-7212-aac0-2007b43c38cb',P_thread=P,B_threads=[B1,'01a12472-3050-77a3-9888-528cb85fb118','01a12472-5afc-7fc0-b650-73ec5baa55a0'],C_thread='01a12472-91b6-7190-8785-9104abfe4dce',mother_scene_writer=B1,current_planning_ref=str((B/'data/state.json').relative_to(ROOT)),user_basis='Explicit user resume: start modeling; only new bounded single-fin task',next_action='B1 execute frozen isolated single fin initial candidate; then A/C review')
d['authorization']=dict(old['authorization'],id='P53_USER_RESUME_SINGLE_FIN',user_quote='启动建模',source='User instruction relayed with saved authorization by source thread 01a129f5-8a82-7102-8182-7ead658efb22',evidence=resume)
d['user_pause']={'active':False,'resumed_at':now.isoformat(),'resume_evidence':resume,'previous_pause_preserved_in':str((B/'backups/control_before_P53.json').relative_to(ROOT))}
d['bounded_trial']={'active':True,'paused':False,'id':'P53_SINGLE_FIN_LOCAL','started_at':now.isoformat(),'hard_stop_at':stop.isoformat(),'allowed_task_ids':[q['task_id']],'authorization_evidence':resume,'plan':plan,'scope':'SURF-C05 single B14.fin.1.2 only; initial1/correction1; old tasks excluded'}
for k,v in [('approved_planning_contracts',plan),('approved_design_briefs',design)]:
 if v not in d[k]:d[k].append(v)
d['planning_assignments']['P53_SURF_C05']={'status':'released','planner_thread_id':P,'B_thread_id':B1,'project_phase':'blockout','operations':['module','check','render'],'write_scope':'isolated_module','planning_contract':plan,'design_contract':design,'module_ids':['B14.fin.1.2'],'output_root':q['output_root'],'initial_allowed':1,'correction_allowed':1,'correction_released':False,'old_global_visual_rounds_retained':3}
inputs=q['inputs']+[ref(ROOT/'tools/resource_runtime.py'),ref(ROOT/'tools/project_journal.py')]
t={'operation':'module','role':'B','thread_id':B1,'scope_revision':d['scope_revision'],'authorization_id':d['authorization']['id'],'writes_model':True,'write_scope':'isolated_module','planning_assignment_id':'P53_SURF_C05','planning_contract':plan,'design_contract':design,'design_references':refs,'task_evidence':q['task_evidence'],'inputs':inputs,'commands_sha256':q['commands_sha256'],'visual_acceptance':['Wide continuous root on complete original hull; no jagged root transitions','Original sweep upper blade tip and position retained','Original full context preserved except declared one-for-one exterior fin replacement','Four original-light views reviewed by A/C before stage release'],'output_roots':[q['output_root']],'log_roots':[q['output_root']+'/logs'],'resource':dict(q['limits'],kind='heavy')}
assert q['task_id'] not in d['tasks'];d['tasks'][q['task_id']]=t
assert all(d['tasks'][k]==v for k,v in old['tasks'].items())
R.payload(d,4194304)
with J.transaction(R.BASE):
 s=R.load_ledger();assert not s['operations'] and not any(s['slots'].values()) and not R.denied();assert sha(control)==json.loads((B/'data/before_resume.json').read_text())['control_sha256'];J.atomic(control,d)
reason=preflight(ROOT,q['argv'],ROOT/q['log'],q['task_id']);assert reason is None,reason
R.authorize(q['argv'],ROOT/q['log'],q['task_id'],420,{})
r={'registered_at':now.isoformat(),'hard_stop_at':stop.isoformat(),'task_id':q['task_id'],'control_sha256':sha(control),'request':ref(qpath),'contract':plan,'guard_passed':True,'resource_authorization_passed':True,'old_task_count_preserved':len(old['tasks']),'old_tasks_allowed':False,'Blender_started':False,'dispatch_pending':True,'argv':q['argv'],'log':q['log'],'journal_store':q['journal_store']}
(B/'data/initial_registration_receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False))
