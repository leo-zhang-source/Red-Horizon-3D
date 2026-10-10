from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());V=ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
p=R/'data/inputs.json';d=json.loads(p.read_text());d['candidate_inventory']=[{'path':str(x.relative_to(ROOT)),'sha256':sha(x),'status':'candidate_not_accepted'} for x in sorted((V/'workfiles').glob('*.blend'))];d['fixed_B_handoff']=[{'path':str(x.relative_to(ROOT)),'sha256':sha(x)} for x in [V/'reports/P_HANDOFF.md',V/'data/frozen_handoff.json']];save(p,d)
p=R/'data/state.json';d=json.loads(p.read_text());d['status']='plan_ready_awaiting_A_fidelity_and_guard_confirmation';d['known_issues']=['v14 R3 fixed but not reopened/checked/rendered; R2 visual failed','v14 original 3 visual repair limit reached: first new task is read-only diagnosis/method review, no blind R4','R2 exhaust blockage / weapon contacts / topology / armor gaps unresolved','20 RCS must restore by A directive; 2 repair_skin protected pending scope review'];d['fixed_handoff']='data/inputs.json#fixed_B_handoff';save(p,d)
for fn in ['SPEC.md','PLAN.md','TASKS.md','C_REVIEW_BASIS.md','INVENTORY.md']:
 p=R/'reports'/fn;s=p.read_text();s+='''\n## 固定交接补充（发布r1时合并）\n既有B已提交P_HANDOFF及frozen_handoff，确认无运行中Blender进程。最新R3 SHA `a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749` 仅保存，未重开、未检查、未渲染；R2只是最后有证据的失败候选。两者不可混用质量结论。精确文件路径见data/inputs.json。\n\n原整舰流程已达三次视觉修正上限；新模块阶段的第一个任务必须是只读诊断R3和替代方法评审，写明哪些证据有效、哪些需更换局部方法。P根据此证据派范围明确的后续修正；拆组/新批次不会重置旧尝试为零，禁止直接全舰R4循环。独立模块诊断/方法准备可并行，不需要等旧B修完全部问题。\n\nA已明确ext.rcs.*未授权取消：20个姿态喷口按v06恢复/保护，不得称为百叶。ext.repair_skin.upper/lower暂保护，只有A确认它们为外部旧造型可替换范围后才能列删除。旧source_snapshot的1650保护集合不足，必须补回这些范围。\n''';p.write_text(s)
# Refresh latest manifest ownership because B has now explicitly frozen R3.
m=json.loads((V/'data/scene_manifest.json').read_text());p=R/'data/module_ownership.json';d=json.loads(p.read_text());d['source_manifest']['sha256']=sha(V/'data/scene_manifest.json');d['candidate_objects']={k:[] for k in ['B_SURFACE','B_WEAPONS','B_CORE']}
for o in m['new']:
 k='B_CORE' if o['id'].startswith('B14.core.') else 'B_WEAPONS' if o['id'].startswith(('B14.laser.','B14.turret0.','B14.turret1.')) else 'B_SURFACE';d['candidate_objects'][k].append(o)
d['RCS_decision']='A confirmed restore/protect 20 RCS';d['source_candidate']='R3 frozen; unchecked';save(p,d)
files=[*sorted((R/'reports').glob('*.md')),R/'data/inputs.json',R/'data/interfaces.json',R/'data/module_ownership.json']
save(R/'data/plan_release.json',{'version':'P01-r1','status':'submitted_to_A_not_dispatched','files':[{'path':str(x.relative_to(ROOT)),'sha256':sha(x)} for x in files]})
print('r1 fixed handoff merged; no model changed')
