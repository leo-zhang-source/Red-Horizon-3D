from pathlib import Path
import json, hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
def write(name,text): (RUN/name).write_text(text,encoding='utf-8')
def js(name,data): write(name,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
model=RUN/'workfiles/main_seat_correction1.blend'
assert sha(model)=='fded2c7295acfe6b67723269365182b27255028e0e3f0d3a0785e71d24c3d2f6'
views={
'main_front':'重型炮体、红色八边光学口和单侧俯仰轴可读；宽座周边可见，但大部分座面在阴影中，不以此图证明低矮效果通过。',
'main_side':'与l0同镜头相比炮体降低、旧独立web消失，座体连接更连续；仍见陡楔和炮体下黑色短颈，未达到可自评通过的低矮座入式。',
'main_rear':'两侧支耳与后盖可读；高侧壳面遮挡固定座，不能据此证明接口没有缝隙或全局低矮。',
'extreme_pose':'世界Z偏航25°/俯仰20°的临时姿态，重型炮体与U架关系可见；前下部留空暴露，不将单姿态图片当连续扫掠或实体包容证明。',
'context':'炮体与舰尾区域位置关系清晰；局部座体尺寸扩大而视觉高度仍受阴影遮蔽，周围为冻结l0/R3环境，不是完成装配舰。',
'low_aft':'完整炮体保留；下方宽座呈喇叭形放射折面，中央颈部仍突出。宽连接改善但与概念的低矮层级座仍有差距。',
'interface_actual':'真实低侧局部图，无隐藏邻件、剖切或透明；可见陡楔与轴承短颈。上炮体在此局部构图外，完整外形见其余图；阴影和遮挡使铜镶边不能可靠分辨，不能用静态图否定重复面实测。'
}
rows='\n'.join('| '+n+' | '+v+' |' for n,v in views.items())
write('reports/CORRECTION1_VISUAL_REVIEW.md',f'''# B24 correction1 原灯诊断视觉检查

角色B_WEAPONS，P05，有限试作P02 correction1，固定模型SHA {sha(model)}。七图均已由B实际打开查看；另重开v09 exterior_proposal.png与v21 l0/main_side.png对照。不是C独立验收，也不是A/用户接受。

结论：**视觉自检不通过，不升检查点。** 相比l0，座体更宽且连续，删除旧独立web后不再是同样的直立板架；但同镜头侧面仍有明显陡楔和黑色短颈，低后视出现喇叭形放射折面。v09低矮层级座的主要识别要求尚不能宣布满足。保留九炮体几何并不能抵消座体效果差距。已冻结的62.198°尾部坡面风险在真实原灯视图中仍可见；没有改灯、提亮或隐藏对象来掩盖。

图在 renders/preview/correction1/，1000×800，Cycles CPU，16采样，原灯/材质/世界。全部渲染33.35秒，进程记录RSS约1.75GB；仅本场景本设置，不是交互性能或游戏帧率。

| 图名 | 实际观察与范围 |
|---|---|
{rows}

真实轴承/铜镶边顶部约238.37836m²、外壁25.12227m²重复表面仍未修复，当前单帧不足以观察时间闪烁。最小槽口提案只解决该技术问题，不能据此放行造型。没有correction2授权，也未开始。C/A后续对同一固定七图和模型自行判断，P组织下一步。
''')
write('reports/CORRECTION1_HANDOFF.md',f'''# P05/B24 固定诊断交接

B_WEAPONS在A v12有限试作决定与P05 SPEC_FREEZE_V2授权下，执行一次P02 correction1；候选固定且不是验收检查点。输出 workfiles/main_seat_correction1.blend，SHA {sha(model)}。P为派工/登记者，C独立检查尚待P安排，A决定造型；B不自行进入correction2、装配、导出或Godot。

## 实际结果

- log17创建并保存一次；1938对象，1913非目标保持；九个炮体同移Z−6且原几何不变，原三挂点保留；完整范围见manifest与log22实际重开检查。
- log22原始全检25/26通过，原结果和失败日志保留。唯一失败为固定座五组三角自交标记；log25精确诊断后，log27按独立5m AABB和同一Decimal80谓词复核**整个实际座体4228三角、50021对**，44640合法共享拓扑、5381不相交、0非法。未 blanket 排除共享顶点或边，未放宽模型间隙标准。属于作者更正检查证据，不是C通过。
- 实际底面2026三角全域对原源面裁剪，0未覆盖；间隙0.00795424..0.00804537m，无最高源面穿透。五处接口面积、九剖面、13支承拓扑及117离散姿态/13整座偏航检查有记录。连续扫掠、完整实体包含和供能连接未证明。
- **仍失败：轴承/镶边真实外表面重复**，顶部238.37835569m²，外壁25.12226555m²；先前BVH方法漏掉共面候选，已保留诊断证据。不能说整体技术已通过。
- 七张原灯图log26完成且B逐张查看。**B视觉自检不通过**：宽连接改善，但侧面陡楔/黑色颈部和低后视喇叭形折面仍明显。具体图证见CORRECTION1_VISUAL_REVIEW.md，不以程序数值抵消设计差距。

## 修复建议与边界

INSET_REPAIR_PROPOSAL.md是唯一bearing的真槽口建议，inlay原几何/铜色不动；原单件承力面积须由P明确改为钛762.181283203＋铜238.377685281=1000.558968484m²，各片及总和仍1%。它不修复当前造型问题，也未实施。不得悄悄降低原检查阈值。

## 交接与恢复

恢复只读本fixed_handoff与state、P05合同/冻结SPEC、A v12、原l0输入SHA。候选不是最后验收模型；现有正式v06继续保持。历史v14三轮、v19a0/a1、P02l0与本correction1均保留，不重置次数。无后台进程，重渲染槽已交还P。P合并registry_update并索引；C/A意见回P后另行派发。当前任务停在固定诊断交接，不需用户重复许可。
''')
s=json.loads((RUN/'data/state.json').read_text());s.update(status='diagnostic_handoff_frozen_visual_and_coplanar_failed',program='original25/26 retained; full seat exact check passes; real bearing/inlay coplanar duplication unresolved; no overall pass',visual='B viewed all7 original-light views plus v09/l0; fails low seat silhouette; C/A pending',next='P receives fixed packet; C independent review/A design disposition; no correction2 authorized',heavy_render_slot='released',running_processes=[])
s['candidate']['technical_status']='reopened scoped checks and exact seat review complete; coplanar duplication unresolved';s['candidate']['visual_status']=s['visual'];s['diagnostic_evidence'] += ['data/all_seat_decimal_check.json','renders/preview/correction1/metrics.json','reports/CORRECTION1_VISUAL_REVIEW.md','reports/INSET_REPAIR_PROPOSAL.md']
js('data/state.json',s)
js('data/registry_update.json',{'run_id':RUN.name,'title':'P05主炮correction1固定诊断：座体全量精确复核、七图与未通过项','status':'fixed_diagnostic_visual_and_coplanar_failed','source_run':'2026-10-08_0056_main_gun_seating_v21','main_artifacts':['reports/CORRECTION1_HANDOFF.md','reports/CORRECTION1_VISUAL_REVIEW.md','reports/INSET_REPAIR_PROPOSAL.md','data/fixed_handoff.json','workfiles/main_seat_correction1.blend'],'tags':['mantis_lux','weapons','P05','diagnostic','candidate_not_accepted'],'note':'P serial merge only; correction1 consumed; correction2 not authorized; no model checkpoint promotion'})
for name in ['SPEC.md','PLAN.md']:
 p=RUN/'reports'/name
 with p.open('a',encoding='utf-8') as f:f.write('\n## Current result, superseding earlier pending status\nP froze SPEC_PROPOSAL_V2/parameters_v2 and released one correction1, now saved and inspected. Full seat exact self-check passes; bearing/inlay coplanar duplication and B visual shape failure remain. Seven diagnostic views actually inspected. See CORRECTION1_HANDOFF.md/state.json; no correction2 or checkpoint promotion authorized.\n')
print('Diagnostic reports and mutable state updated; candidate SHA unchanged; no model operations.')
