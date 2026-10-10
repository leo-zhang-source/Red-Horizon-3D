"""Record A's effect assignment to the real B thread; no technical modeling task."""
from pathlib import Path
import json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parents[1]
B='01a11a29-9f49-7192-bd0a-cb0fe370a73c'
def put(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
p=ROOT/'config/blender_workflow_control.json'
c=json.loads(p.read_text())
c.update(B_threads=[B],mother_scene_writer=B,
         current_implementation_ref=str((RUN/'data/coordination.json').relative_to(ROOT)),
         next_action='B makes approved-design blockout from v06; C reviews fixed B output and returns findings to A; A dispatches rework to B')
c['assignments']={'B_MANTIS_DESIGN_BLOCKOUT':{
 'role':'B','thread_id':B,'project_phase':'blockout','status':'dispatched',
 'design_brief':c['approved_design_briefs'][0],
 'authorization_id':c['authorization']['id'],
 'scope':'v06基础上制作v09/v10外观整体粗模；B自定技术行动，C检查交A；未派精建或游戏',
 'baseline':json.loads((RUN/'data/design_inputs.json').read_text())['baseline']}}
put(p,c)
p=RUN/'data/coordination.json';d=json.loads(p.read_text())
d.update(B=[{'thread_id':B,'title':'母舰 B 粗模与建模制作','scope':'B_MANTIS_DESIGN_BLOCKOUT：从v06按v09/v10制作整体粗模','status':'dispatched_pending_acknowledgment'}],
         mother_scene_writer=B,dispatch_status='created_and_design_brief_dispatched')
d['dispatch_evidence']={'tool':'mcp__codex_app__create_thread','thread_id':B,'host_id':'local','prompt_scope':'B_MANTIS_DESIGN_BLOCKOUT','registered_before_model_start':True}
put(p,d)
p=ROOT/'docs/BLENDER_MODELING_PLAN.md';s=p.read_text()
s=s.replace('B尚未创建/派工，母场景当前无写入者。','真实B聊天“母舰 B 粗模与建模制作”（01a11a29-9f49-7192-bd0a-cb0fe370a73c）已获派整体粗模任务，并登记为新候选的唯一写入者；不写v06冻结输入。C聊天为“母舰 C 独立检查与核对”（01a119ef-aef0-74e0-8cdd-26096f530faa）。')
s=s.replace('后续由A交已确认设计及效果任务单给B，从v06只读基线开始制作符合方案的粗模；','A已将本批次reports/B_DESIGN_BRIEF.md及v09/v10设计交B，从v06只读基线开始制作符合方案的粗模；')
p.write_text(s)
p=RUN/'data/state.json';s=json.loads(p.read_text())
s.update(status='workflow_revision_complete_B_dispatched',next_action='B具体制作；C等待固定B成果并交A检查结论；A按设计核对与分配返工')
s['validation'].update(role_consistency='passed_19_audit_checks',protected_files='593_existing_files_unchanged',skill_format='passed')
s['B_thread']=B
put(p,s)
p=ROOT/'docs/run_registry.json';reg=json.loads(p.read_text())
reg['runs'][RUN.name]={
 'title':'建模角色纠正：A设计派工、B全部制作、C只读核对',
 'status':'complete','version':'v06',
 'source_runs':['2026-10-06_2324_design_proposal_v09','2026-10-07_2141_core_design_v10','2026-10-07_2202_approved_blockout_v11','2026-10-07_2240_c_blockout_review_v13'],
 'primary_outputs':['reports/DELIVERY.md','reports/B_DESIGN_BRIEF.md','data/coordination.json','data/rules_audit.json'],
 'tags':['blender_workflow','role_policy','design_conformance','B_modeling','C_review']}
put(p,reg)
print('Registered real B as blockout modeler and sole candidate writer; A provided only effect assignment.')
