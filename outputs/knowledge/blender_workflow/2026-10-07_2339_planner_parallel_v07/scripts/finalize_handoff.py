"""Record real P dispatch and observed parallel B activity, no model writes."""
from pathlib import Path
import json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());RUN=Path(__file__).resolve().parents[1]
def put(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
pr=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01'
pcoord=json.loads((pr/'data/coordination.json').read_text())
coord=json.loads((RUN/'data/coordination.json').read_text())
coord.update(status='P_released_three_B_dispatched_and_active',planner_coordination_ref=str((pr/'data/coordination.json').relative_to(ROOT)),
             planning_contract=pcoord['planning_contract'],new_B_threads=[pcoord['B_WEAPONS']['thread_id'],pcoord['B_CORE']['thread_id']],
             B_modules={k:pcoord[k] for k in ['B_SURFACE','B_WEAPONS','B_CORE']},
             parallel_evidence={'tool':'mcp__codex_app__wait_threads','observed':'all three active in same snapshot',
                 'cursors':{'B_SURFACE':'e7607489-0d78-4300-87df-0fa71c237810:8','B_WEAPONS':'68306cbf-a47f-4c8e-8219-c8ba4601d2e2:1','B_CORE':'6642de61-8bbf-4479-8c89-f24f7bc9de69:1'},
                 'phase':'fixed R3 diagnosis and local method preparation; no model acceptance claimed'})
put(RUN/'data/coordination.json',coord)
put(RUN/'data/state.json',{'schema_version':1,'run_id':RUN.name,'role':'A','status':'workflow_change_complete_parallel_B_work_active',
 'spec_path':'reports/SPEC.md','plan_path':'reports/PLAN.md','project_stage_ref':'config/blender_workflow_control.json',
 'modeling_by_A':False,'previous_work_preserved':True,
 'validation':{'guard_regressions':'39 passed','migration_audit':'18 passed','skill_format':'passed','frozen_B_files':'34 unchanged'},
 'handoff':'data/coordination.json','next_action':'P coordinates three B module diagnosis and local modeling, C checks single modules and assemblies; A handles design decisions and user presentation',
 'unfinished':['B modules','B assembly','C model review','A design comparison','user blockout review']})
p=RUN/'reports/DELIVERY.md'
s=p.read_text()+'\n## 已发生的派工\n\nP已发布合同并向三位B发送同版任务：表面/推进与唯一装配B 01a11a29-9f49-7192-bd0a-cb0fe370a73c；武器B 01a11a48-c1a8-7c22-a651-aa3e545ca499；核心B 01a11a48-c47c-7eb3-8021-e089b2447a10。一次wait_threads快照显示三者同时active，分别开展本模块固定R3诊断/方法准备。C已收到P发布依据；此时尚无新模块通过或最终拼装通过。\n'
p.write_text(s)
p=ROOT/'docs/run_registry.json';d=json.loads(p.read_text());entry=d['runs'][RUN.name];entry.update(status='complete',primary_outputs=['reports/DELIVERY.md','reports/A_PLAN_REVIEW.md','data/coordination.json','data/transition_audit.json']);put(p,d)
print('Three real B chats active; workflow handoff complete, modeling/review still in progress.')
