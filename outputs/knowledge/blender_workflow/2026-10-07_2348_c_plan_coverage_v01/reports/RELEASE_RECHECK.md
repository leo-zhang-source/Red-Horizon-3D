# P01-r1 正式发布快照复核

**结论：P 已在 A 设计核对后发布并派出三个只读诊断任务；原先两处文字歧义已修正。C 的计划覆盖结论适用于新的发布文件，但仍不代表 R3 或任何模块模型通过。** 当前 `data/plan_release.json` SHA-256 为 `2c03f716255f221db9eb3017105012beaeb1287c03e0f9c3f1e7c504f72e38ab`，状态 `released_by_P_after_A_confirmation`。`data/coordination.json` 登记表面、武器、核心三个真实 B 聊天为 `dispatched_diagnosis`；诊断不等于制作成果交 C 验收。

- `logs/10_plan_consistency_corrected.log` 对新发布清单九份文件重新核 SHA，全部匹配。三组候选对象仍为 48/78/161，互无交叉；1672 保护项与 1003 可替换项互斥，总数 2675。
- `reports/INVENTORY.md` 现已在正文说明 B 的 P_HANDOFF、状态纠正和 R3 固定交接，不再把其写成尚待交接；仍明确 R3 未验证、R2 视觉失败。
- `data/module_ownership.json` 将旧 `hold_restore_until_A_decision` 改为 `restore_protected_ids`，并记录 A 对 20 个 `ext.rcs.*` 与两件 `ext.repair_skin.*` 全部恢复/保护的决定。22 件均在保护集、均不在可替换集。此处只核计划数据，尚未读取 R3 场景证明实际已恢复。
- A 的设计落实核对已由 P 发布清单附 `A_review` 哈希；P 的协调记录列出三个 B 的任务与输出根目录。C 将以本次发布 SHA 与后续具体 C 任务登记为依据，不沿用旧发布前快照作验收命令。

后续仍须 B 提交固定单件或阶段模型、SHA、作者检查、接口和同设计视角图；C 只读实际重开、比较 v06 保护项及 v09/v10 概念，然后把结果同时交 A/P。R3 目前仅为固定未验证诊断输入；未执行 Blender、未出模型质量结论。
