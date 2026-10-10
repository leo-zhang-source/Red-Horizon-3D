# V06-ORIENTATION-CORRECTION
Input and SHA256: data/input.json is frozen v04 0c7a471e9355a4b4fa7dbbd458343d601c41237be32515a1f42b0cfc4a0ed8c5. v05 rejected orientation recorded in data/rejected_source.json. Restore mistakenly removed gun pair by rebuilding from intact v04; remove only weapon.2/3 and ext.weapon.2/3 listed in removal_targets.json.
Task: correct gun pair, relocate/reorient both engines from pointed end to broad end, rebuild load-bearing saddles against actual shell, verify actual exhaust axis and forward identity explicitly. Other geometry, laser, rooms and inlet are protected. Input source_snapshot.json copied from the actual v04 probe and its model hash rechecked; independent checks re-open the real candidate. Snapshot helpers inherited from verified v05, no environment change.
Sequence: build candidate -> independent exact protected regression + direction/attachment/flow checks -> inspect bow/stern/side/detail renders -> save/reopen full and propulsion module -> GLB readback -> register evidence. Up to three local repairs, no failed-source overwrite. User acceptance separate from assistant inspection.
Historical v06 build status: orientation correction completed; evidence and acceptance scope are recorded below.

Completed: 19 full-checkpoint checks, 7 actual-view reviews, exact standalone comparison; orientation explicitly checked in scene and GLB. First build failed at local trailing-edge sampling, one repair passed unchanged contact/clearance requirements. Use v06 checkpoint for further authorized work. User visual acceptance pending.


## 2026-10-06 用户要求追加：后续多聊天建模计划

本段更新计划，不修改或重验v06模型。用户明确入口保持当前位置，后续不迁移入口。外部下一阶段按[当前建模总计划](../../../../../../docs/BLENDER_MODELING_PLAN.md)执行：A总设计聊天提交机械细化方案和装船粗模给用户检查；确认后分派激光炮、保留炮塔、推进器、散热/检修等功能模块给各B聊天；C独立聊天先试装，再逐件检查、分批装配，全部完成后接收A的齐套清单进行总检；C自身装配改动由A或其他未参与者复核，A统一把完整模型交用户验收。

目标分别检查个体细节、整体搭配、结构和功能合理性，不以单体自检通过代替整体效果。已有静态v06为输入基线，不重做已通过范围；新具体设计与动作范围尚未提交审阅，部件任务尚未派发。本次只建立流程，不启动上述模型制作或新的生产聊天。原记录与模型哈希保留，最新用户意见优先。
