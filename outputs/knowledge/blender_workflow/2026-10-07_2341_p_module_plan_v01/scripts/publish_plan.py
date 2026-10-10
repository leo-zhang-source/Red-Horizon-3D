from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
for p in (R/'reports').glob('*.md'):
 s=p.read_text()
 s=s.replace('以下任务当前待A忠实度及登记确认；非模型实现代码。新B的实际聊天ID在创建回执后补coordination，之前不伪称派发。','A已确认设计落实与角色登记，本合同发布；非模型实现代码。新B实际ID及回执见coordination。当前派发三组并行诊断固定R3/替代方法评审，模型修正待P按证据下达范围明确的模块单。')
 s=s.replace('A登记新规则后确认此计划忠实实现原设计，才派新任务；不重问用户已有设计许可。','A已登记新规则并确认此计划忠实实现原设计，现派新任务；不重问用户已有设计许可。')
 s=s.replace('固定P_HANDOFF+A确认','固定P_HANDOFF+A确认均已到齐')
 s=s.replace('ext.repair_skin.upper/lower暂保护，只有A确认它们为外部旧造型可替换范围后才能列删除。','A已确认ext.repair_skin.upper/lower是修补旧裁切缺陷的基础壳补面，必须按v06恢复保护，不属于可删除的检修组件。')
 s=s.replace('未知删除项恢复','22项保护对象恢复')
 s=s.replace('20 RCS和2 repair_skin删除权限待明确，按保护处理','20 RCS和2 repair_skin已明确全部保护恢复')
 s=s.replace('P复核发现ext.rcs/repair_skin删除权限待明确，按保护处理','P复核、A确认ext.rcs/repair_skin共22项全部保护恢复')
 s=s.replace('（待A范围核对）','（A已明确二者全部保护恢复）')
 s=s.replace('22个删除对象列恢复/保护待A决定','22个删除对象经A确认全部恢复/保护')
 s+='\n发布依据：A已确认 `outputs/knowledge/blender_workflow/2026-10-07_2339_planner_parallel_v07/reports/A_PLAN_REVIEW.md`；P可直接派发，无需第二次批准。22件保护恢复责任为表面/装配B；三组读取完整hull+repair_skin作为上下壳上下文。其他原设计不变。\n'
 p.write_text(s)
p=R/'data/module_ownership.json';d=json.loads(p.read_text());d['restore_protected_ids']=d.pop('hold_restore_until_A_decision');d['scope_decision']='A confirmed all 20 RCS and 2 shell repair skins restore/protect';save(p,d)
p=R/'data/state.json';d=json.loads(p.read_text());d['status']='released_dispatching_parallel_diagnosis';d['validation']['A_plan_confirmation']='passed: A_PLAN_REVIEW.md';d['known_issues'][-1]='22 deleted protected RCS/repair_skin objects must restore from v06 and C verify';d['next_action']='three B parallel fixed R3 diagnosis/method review; P issue localized production based on evidence';save(p,d)
p=R/'data/inputs.json';d=json.loads(p.read_text());a=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2339_planner_parallel_v07/reports/A_PLAN_REVIEW.md';d['A_review']={'path':str(a.relative_to(ROOT)),'sha256':sha(a)};save(p,d)
p=R/'data/plan_release.json';d=json.loads(p.read_text());d['status']='released_by_P_after_A_confirmation';d['A_review']={'path':str(a.relative_to(ROOT)),'sha256':sha(a)}
for x in d['files']:x['sha256']=sha(ROOT/x['path'])
save(p,d)
print('published',sha(p))
