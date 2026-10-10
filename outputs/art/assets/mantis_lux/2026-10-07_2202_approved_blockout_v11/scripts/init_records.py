from pathlib import Path
import json, hashlib, shutil
RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p/'AGENTS.md').exists())
RID = RUN.name
A = '01a1149d-1e3e-70b0-958c-31c56f941ff9'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ev(p): return {'path':str(p.relative_to(ROOT)), 'sha256':sha(p)}
def save(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
source=ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/models/checkpoints/mantis_lux_exterior_v06.blend'
designs=[ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/reports/DESIGN_PROPOSAL.md',ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2141_core_design_v10/reports/DESIGN_PROPOSAL.md']
auth={'id':RID+'_user_confirmed','kind':'confirmed_design','scope_revision':RID,'user_quote':'可以可以。那么就直接按照这些设计开干吧','source':'当前聊天'+A+'，用户在v09整体方案与v10核心补充交付后的最新消息','confirmed_designs':[ev(p) for p in designs],'scope':'按外层既定流程启动：A整体粗模→首次粗模审阅→B隔离精建与C检查装配。已有设计确认不重复询问。','chat_coordination':'沿用户既定包含独立聊天的A/B/C制作计划启动，按阶段创建和协调对应角色。','excluded':'不改Godot、一号游戏或内部布局，不恢复v08。'}
save(RUN/'data/user_authorization.json',auth)
(RUN/'reports/APPROVED_DESIGN.md').write_text('# 已确认设计及实施依据\n\n用户原话：“可以可以。那么就直接按照这些设计开干吧”。确认v09整体外观及v10核心补充，哈希见data/user_authorization.json。\n\n包括取消检修/百叶、流线大推进器、统一可动武器、刃鳍、连续脊线、分区装甲及立体环形发射核心。保护朝向、入口、内部、基础舰形与两座炮塔数。A只承担整体粗模，精建分派B，独立检查由C完成。\n\n首次粗模与最终效果仍按外层计划审阅，不把设计确认写成未发生的粗模或最终验收。\n',encoding='utf-8')
save(RUN/'data/input.json',ev(source))
for name in ['common.py','snapshot.py']:
    shutil.copy2(ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/scripts'/name,RUN/'scripts'/name)
protected={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'outputs/art/assets/mantis_lux').rglob('*') if p.is_file() and RUN not in p.parents and p.name!='.DS_Store' and '__pycache__' not in p.parts}
save(RUN/'data/protected_files.json',protected)
save(RUN/'data/state.json',{'run_id':RID,'source_runs':['2026-10-06_2021_orientation_fix_v06','2026-10-06_2324_design_proposal_v09','2026-10-07_2141_core_design_v10'],'project_stage_ref':'config/blender_workflow_control.json','project_stage':'blockout','method_stage':'M1_M2','status':'preparing_authorized_blockout','role':'A','authorization_ref':'data/user_authorization.json','deliverable_kind':'已获准整体粗模，非最终精建','spec_path':'reports/SPEC.md','plan_path':'reports/PLAN.md','manifest_path':'data/scene_manifest.json','candidate':None,'accepted_checkpoint':None,'attempt_count':0,'repair_limit':3,'validation':{'structural':'not_run','visual':'not_run','C_independent':'not_run','design_approval':'confirmed','blockout_user_acceptance':'pending'},'next_action':'只读探查源场景，建立整体粗模并由C复核'})
save(RUN/'data/coordination.json',{'A':{'thread_id':A,'scope':'整体粗模与协调'},'B':[],'C':None,'mother_scene_writer':A,'phase':'blockout','dispatch_status':'B未派工，C待创建','authorization':'data/user_authorization.json'})
cp=ROOT/'config/blender_workflow_control.json'
control=json.loads(cp.read_text())
record={k:auth[k] for k in ['id','kind','scope_revision','user_quote','source']}
record.update(evidence=ev(RUN/'data/user_authorization.json'),design=ev(RUN/'reports/APPROVED_DESIGN.md'))
control.update(project_phase='blockout',scope_revision=RID,authorization=record,tasks={},mother_scene_writer=A,user_basis=auth['user_quote'],current_implementation_ref=str((RUN/'data/state.json').relative_to(ROOT)),next_action='A整体粗模，C独立复核；首次粗模审阅后按确认范围派B精建。')
save(cp,control)
p=ROOT/'docs/BLENDER_MODELING_PLAN.md'
s=p.read_text()
marker='## 当前任务纠正：先交方案，不直接改模型（2026-10-06 用户明确）'
addition='## 当前实施：设计已确认，进入整体粗模（2026-10-07）\n\n用户明确：“可以可以。那么就直接按照这些设计开干吧”。v09整体设计与v10核心补充获确认，依据见 `'+str((RUN/'data/user_authorization.json').relative_to(ROOT))+'`。A制作已授权整体粗模，C先独立复核粗模与接口，B精建在粗模审阅后派发。当前母场景唯一写入者为A，转交C时另登记。以下proposal-only记录描述当时，现行控制为blockout；设计确认不等于粗模或最终验收。\n\n'
assert marker in s
s=s.replace(marker,addition+marker,1).replace('当前母舰为 `proposal`，v10核心补充及v09其余方案尚未确认，执行许可为空','当前母舰为 `blockout`，v09/v10已获用户明确确认；具体操作仍绑定已派任务')
p.write_text(s,encoding='utf-8')
p=ROOT/'docs/MODELING_TASK_CONTROL.md'
s=p.read_text().replace('当前仅对母舰Mantis启用；现行设计仍停在方案阶段。','当前仅对母舰Mantis启用；实际阶段读取控制记录，不从本文示例推断。').replace('当前`project_phase=proposal`、`authorization=null`、`tasks={}`，因此不能执行建模。不得为了运行而修改为虚构确认。','当`project_phase=proposal`、`authorization=null`、`tasks={}`时不能执行建模。2026-10-07用户已明确确认v09/v10并启动实施；采用真实确认及逐任务绑定，不得为运行虚构确认。')
p.write_text(s,encoding='utf-8')
rp=ROOT/'docs/run_registry.json';registry=json.loads(rp.read_text())
registry['runs'][RID]={'title':'母舰v11：已确认v09/v10的整体粗模','status':'in_progress','version':'v11','source_runs':['2026-10-06_2021_orientation_fix_v06','2026-10-06_2324_design_proposal_v09','2026-10-07_2141_core_design_v10'],'primary_outputs':['reports/APPROVED_DESIGN.md','data/state.json'],'tags':['mantis_lux','authorized_blockout','multi_chat']}
save(rp,registry)
print(json.dumps({'run':str(RUN),'source_sha':sha(source),'blender_exists':Path('/Applications/Blender.app/Contents/MacOS/Blender').is_file(),'protected_files':len(protected)},ensure_ascii=False))
