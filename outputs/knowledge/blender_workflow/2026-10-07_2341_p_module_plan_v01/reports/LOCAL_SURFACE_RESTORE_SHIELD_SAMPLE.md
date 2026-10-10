# P局部首件任务 SURFACE_RESTORE_SHIELD_SAMPLE

状态：released；C固定表面视觉退回后，P释放保护恢复与右翼两件局部首件。
B负责人：01a11a29-9f49-7192-bd0a-cb0fe370a73c
output_root：`outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20`。

方法报告：`outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17/reports/METHOD_REVIEW.md` SHA `615c167dcfad595e803ae449b7e16885105f2b72e3b54c84238f93ea49c2dbd0`。

目标/效果：按A明确决定恢复22原保护对象，验证右翼内盾板在完整船壳上下文中的連通板形/厚度/接触；保留v09翼面宽弯盾形方向，不扩大为全舰R4。
允许恢复：data/module_ownership.json的restore_protected_ids精确22项，仅从v06按原几何/变换/父子/材质/关联数据恢复，不改形。允许修正B14.shield.inner.1、B14.shield.root.1；新增仅B17.shield.sample.*。其他板、鳍、脊、推进/武器/核心均保护。若实际面连通必须扩邻接，先列ID和证据给P，不直接全舰构建。
硬指标：1672保护对象齐全且与v06按原属性一致；源模型文件全不变；右翼实体盾板零退化面/不当非流形/缺口，平面盾形轮廓和覆盖关系保留；真实承力底面≤0.02m，不用Solidify前原始上表面间隙代判。完整壳查询含upper/lower及两repair_skin，未命中直接报失败，不回退Z0。恢复22件后排气3580条原实测射线仍应无新增遮挡，入口/通道不得新增侵入。
方法依据：B17从完整壳查询、局部连通裁切面边界/面积、去退化片并定向厚化；P评审同意验证此新方法，具体实现由B定。禁止仅加大焊接公差/平滑法线/改材质藏破面。
视觉：top/右翼盾板斜俯/边缘剖面/repair_zone/整舰上下文，比对v09图04C与原R3；明确只这块修正，其他鳍脊后肩问题仍未关闭。
依赖：可立即独立做，恢复保护项是装配共享底层基线，交付单独restore manifest便于唯一装配者复用；其他两B仍只读v06完整壳作参考，不改其模块。此任务由同一既有B承担，但不是全面装配授权。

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

C退回依据：`outputs/art/assets/mantis_lux/2026-10-08_0027_c_surface_stage_review_v01/reports/SURFACE_STAGE_REVIEW.md` SHA `8689b6922c05ee17d14d84a51f0baf6e763b00e8fda2aeba380c92c80515aa4a`；固定B17交接 `outputs/art/assets/mantis_lux/2026-10-07_2351_surface_propulsion_v17/data/diagnostic_handoff.json` SHA `0c133f4c475aa4ebbd8794345d79e3e56c504dd3c426cd1fa988a93fc967d69e`。本首件覆盖SURF-C01/C02；同机位repair_zone/top/hero中黑洞须真实消失，不能扩大新装甲遮洞。SURF-C03左root.-1退化面与全局三分区、C04后肩、C05八鳍、C06两脊均继续未通过，后续单独派任务。

本任务24个登记ID=22个仅恢复源属性的保护对象+2个可重建盾板；仅两个盾板允许几何变化，22个恢复不得设计重做。restore manifest分开交，装配者以后只按已验收恢复清单引用，当前不获整体装配权限。
