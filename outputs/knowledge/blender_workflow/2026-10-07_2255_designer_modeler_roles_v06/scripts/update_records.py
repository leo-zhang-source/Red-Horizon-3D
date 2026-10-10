"""Administrative role/approval records only; no Blender or model generation."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN = Path(__file__).resolve().parents[1]
OLD = ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11'
def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')
def ev(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
def backup(path):
    dest = RUN/'backups/rejected_v11'/path.relative_to(OLD)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists(): shutil.copy2(path, dest)

designs = [ROOT/'outputs/art/assets/mantis_lux'/batch/name for batch, name in [
 ('2026-10-06_2324_design_proposal_v09','reports/DESIGN_PROPOSAL.md'),
 ('2026-10-06_2324_design_proposal_v09','renders/concept/exterior_proposal.png'),
 ('2026-10-07_2141_core_design_v10','reports/DESIGN_PROPOSAL.md'),
 ('2026-10-07_2141_core_design_v10','renders/concept/energy_core_proposal.png')]]
baseline = ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/models/checkpoints/mantis_lux_exterior_v06.blend'
put(RUN/'data/design_inputs.json', {'baseline':ev(baseline), 'design_references':[ev(p) for p in designs]})
put(RUN/'data/user_role_instruction.json', {
 'source':'当前A聊天01a1149d-1e3e-70b0-958c-31c56f941ff9，用户最新角色纠正',
 'user_quotes':[
 '其实我要的你只是，你现在出包的工作也应该是B干的。你只是设计师，哎。这个你把那个skill和文件啥的都改一下。哎。好的，并且要严格按照设计进行工作。',
 '制作出模儿应该是B干的，A是设计师，B是建模师，C是负责检查核对的。C是负责最终检查和核对的。你这个，你是要把设计交给B，给他们分配任务，A的工作是。然后呢，B没完成就交给C来检查。然后呢，这个C的检查是也要这个，就是结果也要给A。然后呢，这个A再把这个分配给B。然后呢，这个建模方面的所有问题都应该由B来决定。那也不是所有问题，就是具体建模行动。你把这个是需要干啥，要啥效果儿，你就是你把这些给自己写下来。'],
 'interpretation':'A设计派工；B承担包括粗模与技术包的全部制作并决定具体建模方法；C检查阶段成果并最终总检，将结果交A，由A再派B。阶段成果不必等全部精建齐套。原v09/v10设计确认保留。'})
ctlpath=ROOT/'config/blender_workflow_control.json'
ctl=json.loads(ctlpath.read_text())
ctl['approved_design_references']=[ev(p) for p in designs]
ctl['approved_design_briefs']=[ev(RUN/'reports/B_DESIGN_BRIEF.md')]
ctl['role_instruction_evidence']=ev(RUN/'data/user_role_instruction.json')
ctl['candidate_review']['C_review_ref']='outputs/art/assets/mantis_lux/2026-10-07_2240_c_blockout_review_v13/reports/DESIGN_CONFORMANCE_REVIEW.md'
put(ctlpath,ctl)
put(RUN/'data/coordination.json', {
 'A':{'thread_id':ctl['A_thread'],'scope':'设计效果、派工、收C结论并退B'},
 'B':[], 'C':{'thread_id':ctl['C_thread'],'title':'母舰 C 独立检查与核对','scope':'只读独检与最终核对，结果交A','status':'v11已退回，等待B新固定成果'},
 'mother_scene_writer':None,'task_id':'B_MANTIS_DESIGN_BLOCKOUT',
 'dispatch_status':'effect_brief_ready_not_yet_sent',
 'design_brief':ev(RUN/'reports/B_DESIGN_BRIEF.md'),
 'authorization_ref':str((OLD/'data/user_authorization.json').relative_to(ROOT))})
for rel in ['data/state.json','data/coordination.json','reports/A_VISUAL_REVIEW.md','reports/DELIVERY.md','reports/PLAN.md','reports/SPEC.md','previews/index.html']:
    backup(OLD/rel)
s=json.loads((OLD/'data/state.json').read_text())
s.update(current_task='closed_rejected_candidate', next_action='A dispatches approved v09/v10 effect brief to B; B starts from v06; no more work on v11',
         deliverable_kind='已退回的历史粗模候选，不是可用制作基线')
s['validation']['C_independent']='technical_checks_passed_design_conformance_failed_returned_A'
s['superseding_workflow_ref']='docs/BLENDER_MODELING_PLAN.md'
put(OLD/'data/state.json',s)
c=json.loads((OLD/'data/coordination.json').read_text())
c['A']['scope']='当前仅设计与派工；本批次A曾做粗模的历史已被用户纠正'
c['C'].update(title='母舰 C 独立检查与核对',scope='只读独检与最终核对，结论交A',status='design_conformance_failed_returned_A')
c.update(mother_scene_writer=None, dispatch_status='closed_rejected_no_more_model_operations',
         B_start_condition='v09/v10设计已确认，B接A效果任务后从v06制作粗模；不等A先建模',
         current_coordination_ref=str((RUN/'data/coordination.json').relative_to(ROOT)))
put(OLD/'data/coordination.json',c)
notice='> **现行状态更正（2026-10-07）：本v11候选已被用户退回，C判定设计一致性失败；下文为历史记录，不能作为现行派工或通过依据。A只设计与派工，B从v06按已确认v09/v10制作，C只读核对并交A。现行流程见docs/BLENDER_MODELING_PLAN.md。**\n\n'
for rel in ['reports/A_VISUAL_REVIEW.md','reports/DELIVERY.md','reports/PLAN.md','reports/SPEC.md']:
    p=OLD/rel
    if not p.read_text().startswith(notice): p.write_text(notice+p.read_text())
p=OLD/'previews/index.html'
t=p.read_text().replace('MANTIS · v11 整体粗模审阅','MANTIS · v11 已退回候选')
t=t.replace('母舰外部 · 整体粗模</h1>','母舰外部 · v11 已退回</h1>')
t=t.replace('整体粗模待审','设计一致性未通过')
t=t.replace('v09 整体设计与 v10 核心设计获准后的 Blender 实际模型。当前审阅体量、轮廓、模块关系与静态接口；精密装甲细节、完整炮体运动和游戏弹幕将按后续分工制作。',
 '这份历史候选偏离已确认的 v09/v10 设计，已由用户退回。C 的设计一致性复核未通过。保留图片仅用于定位偏差；B 将从 v06 按已确认方案制作新粗模。')
t=t.replace('作者19项重开检查通过；C状态：in_progress。B精建尚未派发，用户粗模接受待确认。','作者19项重开检查与C结构检查通过，但C设计一致性失败；用户已退回，不能作为B制作基线。')
t=t.replace('图中折面及简化部件属于当前粗模；旧船壳核心两侧的黑槽保留。','图中大形偏差必须由B重新落实方案，不能解释成“精建再补”。旧船壳核心两侧的黑槽保留。')
t=t.replace('宽扁喷口与连续承力肩，外部检修件和百叶取消。','待纠正：仍读成下悬管舱，未达到设计的宽扁嵌入喷口与连续后肩。')
t=t.replace('低矮连续脊线与八片刃鳍，部件细节待精建。','待纠正：刃鳍的后掠与根部过渡、脊线与装甲的整体形态尚不符合设计。')
p.write_text(t)
put(RUN/'data/state.json', {
 'run_id':RUN.name,'role':'A','status':'rules_updated_verification_in_progress','deliverable_kind':'流程修订与设计效果任务单；不制作模型',
 'project_stage_ref':'config/blender_workflow_control.json', 'spec_path':'reports/SPEC.md','plan_path':'reports/PLAN.md',
 'accepted_designs':['v09','v10'],'rejected_candidate':'v11', 'modeling_by_A':False,
 'validation':{'guard_tests':'passed','role_consistency':'pending','protected_files':'pending'},
 'next_action':'核验文档与保护文件，按既有制作授权把设计效果任务交B'})
print('Updated approved-reference binding, role evidence, and rejected-candidate notices; no model operations.')
