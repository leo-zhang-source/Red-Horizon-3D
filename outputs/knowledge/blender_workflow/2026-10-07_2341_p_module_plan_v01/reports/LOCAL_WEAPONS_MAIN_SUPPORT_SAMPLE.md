# P局部首件任务 WEAPONS_MAIN_SUPPORT_SAMPLE

状态：released；C固定武器视觉退回后，P释放限定主炮支持首件。
B负责人：01a11a48-c1a8-7c22-a651-aa3e545ca499
output_root：`outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19`。

方法报告：`outputs/art/assets/mantis_lux/2026-10-07_2351_weapons_module_v15/reports/METHOD_REVIEW.md` SHA `4a56f528de0404961f9ec9224b54d0a1893239ab6c5c79572fcd39e1925ea3a0`。

目标/效果：先解决主炮实际承力面及U架/炮体自身相交；保留厚切角光学体、深发射腔与明确两轴。v09图02的低稳承托为视觉标准；不是只求碰撞零。
允许12个ID：B14.laser.fitted_plinth、foundation、bearing、bearing_inlay、yoke.-1、yoke.1、yoke_trim.-1、yoke_trim.1、trunnion.-1、trunnion.1、axle_cap.-1、axle_cap.1；上述简写均统一B14.laser.前缀。新增仅B15.laser.support.*。保护platform/yaw/pitch世界矩阵和所有光学炮体/双炮；这些候选接口先保留作困难样件，不代表原错误高台被设计批准。若固定轴无法兼顾低稳效果与功能，交P说明实际证据，P转A决定效果边界，不悄移炮或签视觉通过。
硬指标：三原mount精确不变；每片真实接触面≤0.02m，报告未命中区，不把主炮48个无壳样本假作接触；允许有清楚连续腹板支撑的悬挑，但不新增船壳。原yaw±25/elev0–20的6姿态及B选中间角采样，自身U架/承托和邻居无非设计穿插；耳轴连接例外必须明确对象对及区域。保留承力截面，不能挖掉整托架换通过。
方法依据：B15完整壳裁切接触垫/面，连续腹板连接真正支承区；局部重塑U架内侧/后侧与回转环避让，保留有效炮体与原挂点。B自主决定拓扑/采样/实现。供能通道按回转中心→U架→耳轴→炮身关系记录，不随意添加外露电缆。
视觉：main_front/main_side/main_rear、接口剖面及极限姿态，核对支架厚度、低稳感、自然贴壳与主炮可识别体块；数值通过但高楔台仍突兀应继续标效果未过，不能自动推广双炮。
依赖/接口：原挂点及v06壳已固定，可独立实现；输出主炮实际包络/动作包络/接触片给表面B，等待其他模块最终版再齐套复验。

输入与原设计绑定（本任务不可分割部分）：
- `outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/models/checkpoints/mantis_lux_exterior_v06.blend` SHA `a052ad3da2686bdf2bef557c763c5b9e51bb593930d994c2012a626cbda4988a`
- `outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/workfiles/candidate_r3.blend` SHA `a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749`
- `outputs/knowledge/blender_workflow/2026-10-07_2255_designer_modeler_roles_v06/reports/B_DESIGN_BRIEF.md` SHA `cf531169c97076cffcb54d4adeaf71b0022e6feec3fce871e731358e83461c86`
- `outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/reports/DESIGN_PROPOSAL.md` SHA `8793d18457be74d159d450815ad692b649b049ec46487e153af6764162fe8798`
- `outputs/art/assets/mantis_lux/2026-10-06_2324_design_proposal_v09/renders/concept/exterior_proposal.png` SHA `ce2c7a286e6b48865e2d92f4d2d0e6179841c592fdca25572dc26ab85e7bff7a`
- `outputs/art/assets/mantis_lux/2026-10-07_2141_core_design_v10/reports/DESIGN_PROPOSAL.md` SHA `f35d6d9ce0ade14e87903b97d311202cfa6ab926a13da13f97dab565e720d410`
- `outputs/art/assets/mantis_lux/2026-10-07_2141_core_design_v10/renders/concept/energy_core_proposal.png` SHA `d805cce9abfe56a79fef8bc80a1b9ba8486ffe2f8e179403312b45222f73941d`

共同约束：原P01-r1所有范围/保护/验收继续有效，合同SHA 2c03f716255f221db9eb3017105012beaeb1287c03e0f9c3f1e7c504f72e38ab。角色仍P计划、B全部模型行动、C独检。原v14三次视觉修正保留；本次经诊断更换局部方法，记录historical_visual_repairs=3，new_method_attempt单独统计，不改写历史。首次执行后最多3轮同范围修正，到限保留候选再评审方法，不继续盲跑。

禁止改v06/v14/诊断批次、他B目录、Godot、旧游戏、current；所有模型/图/日志/脚本只在任务output_root。独立集合可带冻结只读上下文，但需明确reference-only并从装配交付排除；绝不追加第二套船壳/挂点。P不编生产代码，B负责具体实现和技术任务/脚本/参数。所有命令经journal，B提交登记JSON给P串行登记。

保护：原壳hull.*与repair_skin.*、20 RCS、入口/内部core.*及路线、三mount矩阵（≤0.00001m），原材质/灯光/世界/相机，所有非本任务ID的候选对象存在/求值几何/变换/父子/材质/可见/自定义属性。仅允许显式恢复源22对象的任务可以新增它们；其他B保留R3原缺失作为已知上下文缺陷，但自检测量读取完整v06源，不替别B恢复。

自检与交付：新候选实际重开，固定SHA、输入/脚本/参数/依赖清单，定义真实承力片的边界及面内采样、signed gap≤0.02m和穿入报告，非目标全量对比，实体无新增退化/非流形，记录对象/求值三角形增量/耗时/RSS。沿用全舰3600对象/400000求值三角形；首件不以增加密度掩盖主形。真实近景+侧面+接口/剖面+上下文图，逐项设计要求→实际表现→证据。不能拿最小点、原始上表面、外壳包络当承力通过。B自检不代C独检，固定结果交C/A/P。

C独立按同版合同复验：首件效果/真实接触与结构、保护和接口、原诊断问题是否关闭；未修改部分的旧失败不虚称修好。首件通过只准P下一局部任务，不等于整模块/整舰/首次用户粗模通过，不自动复制到其他部件、精建或最终导出。

C退回依据：`outputs/art/assets/mantis_lux/2026-10-08_0017_c_weapons_stage_review_v01/reports/WEAPONS_STAGE_REVIEW.md` SHA `4c2b48a28e2f1167a5137179c455503b8e5fbed7a686f2b333397836b3e8447d`；固定诊断交接 `outputs/art/assets/mantis_lux/2026-10-07_2351_weapons_module_v15/data/fixed_handoff.json` SHA `57f1d497d07f60c0942d6a88349f8bcd4c57c67da1875609e666aa0826189758`。本首件只处理WEAP-C01及C03的主炮部分；双炮和顶光件WEAP-C02仍未修改/未通过。

A效果边界（2026-10-08真实消息）：厚光学腔、短厚炮口和同族切角语言保留；低稳贴壳、有真实承托、发光节点嵌入结构均为原要求，无须重复设计批准。固定三挂点和有效主形；如必须改挂点、主轮廓或功能/动作设计，先交A。B具体方法自主，技术自检不覆盖C视觉失败。
