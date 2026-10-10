from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
P=json.loads((RUN/'data/proposed_parameters.json').read_text());D=json.loads((RUN/'data/full_actual_geometry.json').read_text());C=json.loads((RUN/'data/full_context_preflight.json').read_text());E=json.loads((RUN/'data/precise_conflict_diagnosis.json').read_text());N=json.loads((RUN/'data/interface_height_notes.json').read_text())
write=lambda p,t:(RUN/p).write_text(t,encoding='utf-8')
js=lambda p,d:write(p,json.dumps(d,ensure_ascii=False,indent=2)+'\n')
manifest=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json').read_text())['objects']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
objects={}
for name,rec in manifest.items():
 kind='rigid_body_common_translation_only' if name in P['body_ids'] else 'root_numeric_pose_only' if name.endswith(('.platform','.yaw','.pitch')) else 'proposed_support_profile_or_rigid_joint_update'
 objects[name]={'source_parent':rec['parent'],'source_world_matrix':rec['matrix'],'source_collections':rec['collections'],'proposed_change':kind,'actual_object_exists':name in D['current']}
js('data/scene_manifest.json',{'role':'numeric proposal mapping only; no scene changed','source_candidate':D['source'],'source_owned':objects,'owned_count':len(objects),'protected_non_target_ids':[n for n in D['current'] if n not in objects],'protected_count':1913,'original_mounts':{n:D['current'][n]['matrix'] for n in ['laser.mount','weapon.0.mount','weapon.1.mount']},'new_ids':[],'removed_ids':[],'historically_absent_ids_not_existing':P['source_absent_do_not_recreate'],'expected_future_object_count_if_same_scope':1938,'unmodified_actual_candidate_objects':1938,'dependency':'all model input/context frozen; full22 restored v06 entries diagnostic only, not inserted'})
write('reports/PROPOSAL.md','''# P12 / B31 唯一炮座数值方案：未满足放行条件

**不建议冻结correction2，不建模。** B完成了一套可具体核对的布局及完整源/邻件预检、三组同尺度图，但固定座穿过受保护脊线，且整体楔体比B24明显增大。P已实际打开同组三图，认为未达到A0353低矮融入。此处是有证据的失败提案，不证明不存在其他满足设计的布局；未自行多套搜索，未消耗模型修正次数。

## 单一布局与差异

相对固定B24，九个炮体共同平移(0,+42,+42)m；局部网格、材质与九件相互关系不变。yaw=(0,-736,117)，世界Z±25°；pitch=(0,-704,157)，独立X 0–20°俯仰，中性向−Y、无附加滚转。原三挂点世界矩阵与1913非目标不动。炮体、动作轴与耳轴是分开的提案数值，不能把轴线改变说成原挂点移动。

固定座足印X±78、Y−825..−668，四角切角，156×157m，投影24302m²。下表面依原始最高源三角+.008m；上表面为max(源+2, min(水平112、纵向尾坡、两侧切角平面))，不以径向扇形锥组织外形，不是装饰罩。具体四平面系数、32个源三角ID、484个解析分区在参数与seat_exact_domains.json。底面无缺域，解析厚度1.992..46.4964m。数值参考三角在侧边分区处出现微小相交旗标，见下文，不宣称实际拓扑通过。

foundation r12..46 / Z112..114；bearing r12..44 / Z114..117，r42..44、Z116.4..117处留真实L形槽；铜圈占该槽，金属与铜外壁/顶部互补。旋转托架为64段128×88椭圆、Z117..123.5。两侧支臂X[-60,-48]/[48,60]，底面Y−750..−722，每侧336m²；短厚曲折侧廓的全部YZ点见参数。耳轴/帽/侧饰相对B24共同(0,+32,+27)，九炮体有自己独立但统一的共同刚移；不逐件改形。

回转外径88与上托宽128比0.6875，比B24的40/120改善；回转层5m，不再靠窄柱承力。固定座与foundation接口6185.273623m²，foundation→bearing及顶层总承力5620.694895m²，其中钛5081.208555＋铜539.486340。铜→钛槽底539.486340，隐蔽r42侧壁为明确装配接触；全部面积维持1%标准。不是把原单件检查偷偷缩小。无新增/删除对象，25个现有owned包括3根+9炮体+13支承，预期仍1938；四个旧B15 web在输入中已经不存在，不假称删除或重建。

## 实际预检与已知冲突

- log07经已登记B31_FULL_CONTEXT_PROBE，实际提取1938对象和22个v06恢复对象。完整非目标含1857网格、96573三角，无ROI遗漏；不插入/修改/保存任何对象。
- 117个九炮体实际三角姿态和13组支承偏航对全部邻件作独立AABB与三角SAT数值预检，96481候选三角对。炮体/旋转支承未报邻件表面相交；光学体与水平托架的全三角线性高度下界在所测姿态为7m，托架/固定座为5m。侧支臂与炮体局部X至少3m，俯仰不改变该X关系。同边偏航刚移保留它。上述不是连续扫掠或完整实体包含证明。
- **固定座冲突确证**：Decimal80对全部相关AABB候选再次核验，脊线B14.spine.stern为62对真相交，包络X±30.35718、Y−679.74753..−668、Z110.97347..117.12389；5个原始顶点被座体包入，最深1.40012m。脊线铜条B14.spine.inlay.stern为12对真相交，Y−672.46502..−670.62882；4个顶点包入，最深1.41301m。这些均是保护对象，不能改掉或整体豁免来放行。
- hull.upper原SAT3旗标，经精确复核仍有2个极窄相交记录，位于Y−668、X43.06624352..43.06624495，跨度约1.43微米；另有16个候选对涉及解析参考中的退化片。保留数据，未把它直接判成已修复或将.008m构造定义等同实际网格不穿透。方案本身已有实质冲突，未进行无边界拓扑迭代。
- 耳轴中心线与实际炮体相交X±39.69230769，轴端X±33，中心线嵌入6.69230769m。这里只证明轴线关系；整个轴承孔/圆柱、实体接触和运动摩擦面须在未来实际模型按明确允许区域重验，不用轴线代替完整连接。

## 高度来源：必要约束与本次选择分开

在**本次选定的**中心/46半径基础足印下，原源最高Z107.3362748；按+.008m名义底面所需水平顶最低界107.3442748。这仅为所选足印的非穿透必要下界。

平台112比该界多4.6557252m；基础2m、回转3m、frame6.5m、7m炮体下方余量均是本方案选择，非原设计不可动尺寸。原B24炮体最低88.5，所选frame顶123.5，为这套水平分离布局选上移42得到130.5与7m余量；不能据此说所有可行方案都必须升42m。+42Y、yaw前移52m、156×157足印也是本次选择，不是碰撞证明的唯一解。56.6048°尾坡与46.4964m最大厚度是这些选择和实测斜源面共同产生的结果。没有证明全局最优或不可实现性。

## 视觉核对与下一步

B实际查看side/front/low_aft_comparison.png，所有炮体、支承及座体完整。宽环和短厚支承关系可读，但侧图显示明显更大的独立楔台，前/低尾图也暴露增大的高台。与A0353“低矮宽整融入”仍不一致；不因数学无缺域而放行。未输出任何新模型或新模型渲染。

P接收固定包→A判断效果/是否需要进一步明确约束，C可只读审查验证覆盖；本提案不自动进入模型。后续若另派方案或实施，保留原源、脊线、九炮体、动作和挂点边界；必要改变受保护效果时由A决定。P02已用correction1，剩最多2；本数值提案用0。B24完整固定包不改，原v06继续为已有正式基线。
''')
write('reports/FIGURE_REVIEW.md','''# B实际查看三组二维图

side_comparison.png：完整同尺度真剖与标明侧层虚线投影。旧/新都显示整个九炮体，右侧宽环成功消除明显细颈比例，但固定座轮廓扩大成更高更长的楔体，整体上移42m可见，判定仍有设计偏差。

front_comparison.png：半透明正向投影，显示双厚支承/88m回转与128m托架的关系；底座投影块显著增大，不能自评低矮。灰虚线是同一真实源足印边界参考，不是悬空装饰底板。

low_aft_comparison.png：25°水平斜向、12°俯仰的二维正交投影，展示非径向平面组织和宽环；新的宽大楔台仍主导下部。各零件半透明投影不等同表面遮挡渲染，线/色有图内说明。P也实际查看并未认可。

三图均1600×1060、2.36px/m，完整画布由sharp栅格化，无QuickLook裁剪。只绘原舰体局部源参考，全船未画；炮体/支承/固定座没有裁掉。完整邻件预检另由真实全数据完成，不能从图中未绘脊线推断无冲突。未改原灯或创建任何Blender场景。
''')
write('reports/CHECK_PLAN.md','''# 尚未执行的未来模型验收要求

本方案失败，以下只是供P/C核检查覆盖，绝不放行模型。

1. P须另有经A边界审查后的数值方案/实际任务SHA。B只改列明25owned（9炮体只能共同刚移）；原挂点及1913非目标的存在/几何/矩阵/父子/材质/相机/灯/世界/集合都做前后精确快照。22恢复对象仅由唯一装配B处理。
2. 固定座实际float32下表面对完整源三角域进行裁剪求最高层及完整误差极值，0缺域、无最高面穿透，间隙仍≤.02m。处理真实全源层边界和数值小片，不允许用解析构造公式替代实际网格。包括完整上/下/外侧实体、边流形、定向/正体积/自交，独立AABB候选与稳定谓词，不 blanket 排除共享顶点。
3. 上述明确承力面积各片/合计1%，原面积改变依据新规格明确登记。真槽铜/钛顶部和外壁重复面积0，只有槽底与r42内侧是预先指定隐蔽接触。连续承力链至少包括双支臂实际截面、整个耳轴到炮体的有界连接，不只中心射线。
4. 全1913非目标＋22恢复件，不空间裁剪漏掉入口/脊线/邻件。原root world语义保留，所有离散yaw/pitch及内部U/炮体/环面、实测三角和完整实体包容分别检查。需要连续扫掠时明确补算法/采样误差上界；不得把117采样说成连续。任何脊线相交先拒绝，不用对象豁免。
5. 同原灯/材质/世界/机位七图front/side/rear/extreme/context/low_aft/interface全部真渲染，完整九炮体和关键座体，B实际看后C独立重新开模型、独立程序与图审。图要显露高台、细颈和低尾组织，不调灯掩盖。数值和效果都通过才考虑阶段检查点，用户最终审阅点不变。
6. 若进入模型阶段，保存/重开/资源依赖/对象和三角预算、运行硬件及耗时记实。当前没有新模型，因此这些项目一律未测；本批无导出、装配、Godot或全舰完成结论。
''')
state=json.loads((RUN/'data/state.json').read_text());state.update(status='single_numeric_proposal_rejected_ready_for_P_A_disposition',program='full source-domain numerical proposal complete; exact protected-spine conflict confirmed; microscopic hull-boundary flags retained; no model approval',visual='B and P viewed all3 full same-scale diagrams; enlarged wedge/high platform does not meet A0353',known_risks=['62 spine and12 bronze-inlay exact intersecting triangle pairs','fixed seat up to46.4964m thickness and56.6048deg aft ramp','two microscopic source-boundary reference intersections, no built topology proof','continuous sweep/solid containment/joint full region not proven'],next='freeze evidence and send P for A effect judgment; no automatic second proposal or model',running_processes=[],candidate='none; only frozen B24 read',full_context_extraction={'objects':1938,'restored':22,'blender':'5.2.1 LTS'},last_accepted_baseline='v06 remains; B24 is failed input, not checkpoint')
js('data/state.json',state)
js('data/registry_update.json',{'run_id':RUN.name,'title':'P12主炮宽环纵向座唯一数值提案：脊线冲突与高台风险已量化','status':'failed_numeric_proposal_fixed_no_model','source_run':'2026-10-08_0201_main_seat_repair_v24','main_artifacts':['reports/PROPOSAL.md','reports/FIGURE_REVIEW.md','reports/CHECK_PLAN.md','data/fixed_handoff.json','renders/preview/side_comparison.png','renders/preview/front_comparison.png','renders/preview/low_aft_comparison.png'],'tags':['mantis_lux','weapons','P12','numeric_proposal','not_accepted'],'note':'P serial registration; proposal consumes0 model attempts; P02 used1 remaining2; protected scope unchanged'})
for f in ['SPEC.md','PLAN.md']:
 with (RUN/'reports'/f).open('a',encoding='utf-8') as out:out.write('\n## 本轮完成状态\n唯一数值提案完成但不通过：完整提取1938+22，脊线真实冲突及较大楔台视觉偏差已核实。报告PROPOSAL/FIGURE_REVIEW/CHECK_PLAN和固定证据交P→A。无模型创建、修正次数消耗或自动第二布局。\n')
print('One failed numerical proposal fully documented; no model operations.')
