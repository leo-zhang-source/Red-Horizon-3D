# P局部首件任务 CORE_CONTACT_SAMPLE

状态：released；C固定核心视觉退回后，P已完成局部替代方法评审，现释放本首件模型任务。
B负责人：01a11a48-c47c-7eb3-8021-e089b2447a10
output_root：`outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18`。

方法报告：`outputs/art/assets/mantis_lux/2026-10-07_2351_core_module_v16/reports/DIAGNOSIS.md` SHA `e2c4aae6ac2535f60aacfed41ab817983a97394ee6c7fdcbbe3ae1fb9f2d7ae0`。

目标/效果：验证一个跨层宽支撑扇区的真实落座、基座贴壳和环带暗结构承托，保留v10低宽嵌入/凹盆/分段/宽跨层识别。当前只修承力首件，不把整个核心重建。设计视角为v10侧面层次及主透视。
允许ID：B14.core.base.05/.06、pressure.05/.06、basin.05/.06、emitter.05/.06、brace.0、brace.inset.0；新增仅B16.core.contact.*和B16.core.band_backing.*。这些ID构成靠brace.0世界+Y方向（90度）的两相邻分段扇区；B应先核验实际覆盖，若邻接需更多段，提交具体ID/理由给P追加，不能悄扩全环。B14.core.root、brace.root.0及全部其他22段/7条支撑/透镜/亮核/其材质默认保护。
硬指标：XY(0,-67.5)不变，基座外r193与既有支撑世界足迹不扩，保留发射带r150–165/Z243–249作为接口初值，样件承力片逐面≤0.02m且无明显互穿。环带红光可见且嵌在暗结构中，不用封死整圈或删除宽支撑解决48/216射线命中。此首件可先披露发射净空未解决，不签功能通过；后续真实生成面需从可辨外侧发射区开始并检查自身支撑，涉及改变设计功能交A。
方法依据：B16选定逐真实承力XY查询完整壳、封闭局部截面、明确外脚/肩/内落点，拒绝沿r193一份高程复用到r179/192。P同意评审此方法，由B自主实现。
视觉：core_low/core_side/支撑外脚与内落点近景，应看出宽带真实压住各层、环带有暗背衬，不再漂在层间；与未改段并列比较。透镜红罩及其视觉失败保留未关闭，另派后续光学首件，不用本次通过覆盖。
依赖/接口：只读v06完整壳与R3其他模块即可；无需等武器/表面完成。装配依赖此后完整模块C通过及r2接口冻结。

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

C退回依据：`outputs/art/assets/mantis_lux/2026-10-08_0008_c_core_stage_review_v01/reports/CORE_STAGE_REVIEW.md` SHA `4f154f9eb6c91688f3448a6831bd872878a3125aa5320aace412fa34e1191e80`。本首件覆盖CORE-C02/C03/C04的一个扇区，不关闭全环或CORE-C01。

A设计效果决定（来自A向P的真实消息，2026-10-08）：保留低宽圆形/分段/八支撑；内盆+浅透镜+内部亮核可读，压环/暗结构/环带有真实承托，外脚/肩/内落点清楚。环带外侧保持错位环形来源；在既定设计内可调整支撑局部截面/连接和真实生成面以避免自身遮挡，不减少支撑数量、不写游戏代码。主轮廓或功能关系变化交A；这是修回原设计，非新批准。首件不强制解决整圈弹道，但不得据48/216射线报告冒充C几何通过。
