"""Record immediate P handoff; preserve all live B tasks and frozen source evidence."""
from pathlib import Path
import hashlib,json,os
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parents[1]
def put(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def ev(p): return {'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
instruction=RUN/'data/user_instruction.json'
put(instruction,{'source':'A聊天用户最新两条消息','latest_quote':'算了，现在就改为这个，不用把之前的内容删了，但是这个系统还是改变了，就是直接现在开始执行这一套流程。','scope':'A设计交P，P拆模块和建模/自检计划，派多个B并同步C；多个B并行，指定B装配，C单件及最终整体检查；立即切换保留旧内容。'})
p=ROOT/'config/blender_workflow_control.json';raw=p.read_bytes();c=json.loads(raw)
task_snapshot=dict(c['tasks'])
c.update(P_thread='01a11a3c-0039-74d2-bbd6-3ea560c215ce',planner_required=True,
         approved_planning_contracts=[],planning_assignments={},
         role_policy='A_design_P_plan_dispatch_multi_B_model_C_independent_review_v3',
         workflow_revision='2026-10-07_immediate_planner_parallel',
         next_action='P inventories frozen B14 handoff and publishes modular plan/self-checks; P dispatches multiple isolated B tasks and C; preserve all prior work')
c['planner_transition']={'status':'await_P_plan_release','immediate':True,'preserve_previous_files':True,
 'instruction_evidence':ev(instruction),'B_handoff':'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/reports/P_HANDOFF.md',
 'previous_authorization_retained':True,'old_task_ids_retained':list(task_snapshot)}
if p.read_bytes()!=raw: raise RuntimeError('Control changed concurrently; re-read and merge without overwriting B updates.')
temp=p.with_name('.blender_workflow_control.planner.tmp');put(temp,c);os.replace(temp,p)
put(RUN/'data/control_transition.json',{'tasks_before':task_snapshot,'instruction':ev(instruction),'P_thread':c['P_thread'],'role_policy':c['role_policy']})
handoff=ROOT/c['planner_transition']['B_handoff']
broot=handoff.parents[1]
protected={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in broot.rglob('*') if p.is_file() and p.suffix in {'.blend','.blend1','.png','.glb','.py'}}
put(RUN/'data/preserved_B_files.json',protected)
put(RUN/'data/coordination.json',{'A':c['A_thread'],'P':c['P_thread'],'B_existing':c['B_threads'],'C':c['C_thread'],
 'status':'P_planning_after_B_frozen_handoff','new_B_threads':[],'B_handoff':ev(handoff),
 'scope':'立即切换，保留旧内容；未派新B不称已并行','transition_control':'config/blender_workflow_control.json'})
print('P registered, original tasks retained:',len(task_snapshot),'frozen B model/image/script files:',len(protected))
