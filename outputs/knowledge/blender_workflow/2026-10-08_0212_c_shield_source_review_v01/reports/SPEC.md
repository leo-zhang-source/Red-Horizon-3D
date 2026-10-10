# C 翼盾源面与支座提案独立审查规格

任务 ID：C_P04_SHIELD_SOURCE_REVIEW。项目仍在已授权粗模阶段；P04 是只读前置测量，C 不建模、不装配或接受失败A4。角色与流程按项目 `AGENTS.md`、`docs/BLENDER_MODELING_PLAN.md`、control；当前两块右翼盾原始源/候选脚由B_SURFACE提供。

冻结输入：B23 `data/fixed_handoff.json` SHA-256 `b1e4dd1f4033a3d333c0e6fde39540d73a3f3a822ec3e761fdd8521d6f26daa2`；其中列44文件、11源绑定和v20元数据修订。v06/R3/a4/设计/合同的逐项原路径与SHA在封包；C实际核对见`data/audit.json`。A后续定向修订 `outputs/knowledge/blender_workflow/2026-10-08_0214_shield_partition_boundary_v11/reports/DECISION.md` SHA-256 `140fb13e34de9b566e8afb2958aa4d735aec7b8b76493f2d318c4a606b45d4c3`；其仅授权下一步只读边线/大面划分提案，未授权模型。

允许修改：仅本C批次报告、审计脚本、数据、日志。禁止改v06/R3/a4/B23任何源、模型、场景或游戏。

硬性审查：固定包字节和源绑定；从原始源三角独立重算两处最高面高度、见证三角、0.65坡度包络边隙；八片脚的面积、名义域内位置、对应源三角完整面积余量、与所有上层源三角交叠是否存在更高层；独立查看覆盖网格精度残余及1946/2067样本命中。此为冻结数据复算，非C Blender重新提取。0.02m承力标准不变，但此处没有实造承力面。

视觉/几何下一门槛：当前无新模型或新造型图，不能视觉放行。后续必须由A先看具体边线/分缝面积变化；P另派最后局部修正后，真实支座、顶/底/侧面全域、连接/跨度、拓扑、自交、保护、原灯多视角均须C实际检查。8脚能落地不等于整板可行。

交付：`reports/SHIELD_SOURCE_REVIEW.md`、`data/audit.json`、审计脚本与journal日志。C本轮一次只读审查；B剩余一次几何修正未消耗，下一步按A v11做不改模型的局部划分提案。
