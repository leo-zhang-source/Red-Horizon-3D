# B14 冻结交接给 P

**状态：流程切换时冻结的未验收粗模；不是完成或通过的整舰。** A于本聊天转达用户最新要求：立即切换 A设计→P计划→多个B并行→B装配→C检查，当前命令结束后冻结，旧成果不删。本记录优先于本批次早期PLAN中的单B整舰后续步骤。

B：`01a11a29-9f49-7192-bd0a-cb0fe370a73c`；A：`01a1149d-1e3e-70b0-958c-31c56f941ff9`；P：`01a11a3c-0039-74d2-bbd6-3ea560c215ce`；C：`01a119ef-aef0-74e0-8cdd-26096f530faa`。P后续拆分/派工；本B不再独自继续全舰循环。本轮未交C独检、未获A效果通过或用户粗模认可。

## 固定文件与证据范围

路径均相对本批次 `outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14/`。

| 文件 | SHA-256 | 实际状态 |
|---|---|---|
| `workfiles/candidate_r3.blend` | `a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749` | 最新固定候选；`logs/14_build_r3.log`确认保存，1937对象。接到切换要求时这条命令正在执行；命令结束后没有启动重开、检查、渲染。R3效果和保护回归均未验证。 |
| `workfiles/candidate_r2.blend` | `e7eb608ced688434a28653d8b31ced2c21af662bb9e928816a5c64d45d95b1d2` | 最后有重开/程序/12视角的版本；作者视觉未通过，排气检查失败，不得作已验收基线。 |
| `workfiles/candidate_r1.blend` | `09198cde5fe1ac37e1f94491ed4030da4305681cfa748f1a65af2ad24e21506c` | 保留第一次视觉修正及失败证据。 |
| `workfiles/candidate_r0.blend` | `24dd404a0543ae377d7a36528c1bafefaac82f3c12698e965133057e9b68024e` | 首次实际候选，保留失败证据。 |

正式续接基线仍为 `../2026-10-06_2021_orientation_fix_v06/models/checkpoints/mantis_lux_exterior_v06.blend`，SHA `a052ad3da2686bdf2bef557c763c5b9e51bb593930d994c2012a626cbda4988a`；没有将B14提升为正式检查点，current仍指v06。v11/v08模型或脚本没有作为本次输入。

## 已制作模块、接口与可复用内容

以下是已经实际生成的粗模组件，不代表质量验收通过。所有新对象以 `B14.` 开头，稳定ID与名称相同，位于集合 `B14_APPROVED_DESIGN_BLOCKOUT`。完整对象/父子/模块名单见 `data/scene_manifest.json`，该清单对应最新R3。

| 模块 | 对象/接口 | 现有结果与复用边界 |
|---|---|---|
| 删除项 | `data/removal_targets.json` 的1025项 | 从v06清单重新选定外部重设计/删除范围；保留三个挂点。R2确认旧目标不存在，腹部无原检修附件。禁止扩大到内部 `core.*`。 |
| 推进 | `B14.drive.*`；world X±360，排气-Y | 宽174m、高55m切角扁口、内腔与青色喉口、连续宽肩/下承力壳。R3出口前缘Y=-815（R2为-777）、肩延至-799，避开原壳尾缘是待复测修正。宽肩尚显成独立盖面，与后肩装甲结合不足。 |
| 主炮 | 保护 `laser.mount`=(0,-650,30)；`B14.laser.platform/yaw/pitch` | 切角多段光学壳、深层套口、U架、耳轴、回转环和贴壳底台。可复用两轴层级与18姿态检查方法。R2底台过高且接缝不够自然，不能视为最终低稳底座效果。 |
| 双管炮 | 保护 `weapon.0/1.mount`=(±633,-285,173.769…)、原scale=1.5 | `B14.turret0/1.*`，世界尺寸显式消除父级缩放影响；双短厚套口、切角护罩、俯仰/回转。近景可辨家族关系，但壳/口仍过简、底台显高，留给后续效果复核。 |
| 核心 | `B14.core.root`=(0,-67.5,0)；`B14.core.*` | 低宽贴壳基座、24分段压环/发射带、8宽跨层支撑、内盆、小浅红透镜和亮核。R2俯/低视角均实际看到三层和支撑，可作为未验收候选参考；亮核仍像实心亮点，透镜/压环细节比概念简化。 |
| 舰体表面 | `B14.spear.* / shield.* / shoulder.* / spine.* / fin.*` | 显式设计板轮廓、前后渐缩脊线、8后掠鳍。R2装甲裁切筛选有错误，图中三类板形缺失；刃鳍表面/根部折线和脊线鼓包感未通过。R3更改裁切判定/刃鳍中脊曲线，尚未看图。不可把R3脚本修正当作已修复。 |

`scripts/build.py` 是R3实际执行脚本；`build_attempt0.txt/build_r0.txt/build_r1.txt/build_r2.txt`保留早期代码证据。`scene_records.py` 为快照工具；`probe.py` 为源场景只读探测；`check.py` 为重开回归；`render.py` 为临时检查相机、不保存模型；`spatial_check.py` 是已准备的R3参数版本但**未执行R3**。旧任务哈希随脚本变化已过期，后续必须根据P新派工重新登记；不要重用旧命令作为新授权。

## 确认设计与保护证据

已实际打开v09整体图与v10核心图，完整输入路径/SHA在 `data/inputs.json`。效果合同仍为A的 `2026-10-07_2255_designer_modeler_roles_v06/reports/B_DESIGN_BRIEF.md`。基础壳1800×2610米、+Y舰首/-Y舰尾、入口/内部/灯光/旧相机/材质保护。

`data/probe.json`记录实际环境与挂点/表面：Blender 5.2.1 LTS、`/Applications/Blender.app/Contents/MacOS/Blender`、macOS 27.0.1 arm64、Cycles CPU。未新增依赖。检查渲染1320×990、16 samples，原灯光；腹视仅临时补光，未写入blend。

`data/protected_source.json`是v06实际场景快照。R2的 `data/check_candidate_r2.json` 有15项通过：1650非目标对象（存在/变换/父子/求值几何/材料/可见性/属性）精确一致，原材质/世界一致，原壳界限、删除项、主要数量、依赖及1937对象/97811求值三角形预算检查通过。**这个passed仅指所列15项，未把拓扑观察、设计忠实度和空间测试并入通过。**

R2拓扑观察仍有6个非流形对象、2个退化面对象，具体名单见该JSON；其中完整环段端盖和裁切板是待修项。R3仅改了完整环段端盖，未验证结果。R0材料/世界失败是比较函数元组与JSON列表未归一化，修正比较后R1/R2原数据一致；未降低保护标准。

`data/spatial_check_r2.json`：三门武器各6个静态极限/中间姿态（yaw -25/0/25、仰角0/20）对真实船壳/装甲/鳍/脊线/核心/推进/入口几何无相交。不是完整扫掠、自己U架或供能线验证。入口接近区无新物体AABB覆盖。18条-Y排气射线有2条被挡，因此排气未通过；R3后移出口待复测。

## 真实视觉结论与后续建议

R2的12张 `renders/preview/candidate_r2/` 已全部实际查看；R0四张、R1 top/propulsion/fin/core_low也实看。主要方向的改进不能抵消以下失败：装甲分区丢失、刃鳍局部折面、宽肩仍像一片独立盖板、脊线体积偏鼓、武器底台偏高。三角化重采样曾导致噪乱阴影；R2改为源网格裁切时错误依赖法线方向，R3改按真实表面归属检测。此诊断未用新R3渲染证实。

本轮记录一次构建API错误修复、三轮模型视觉修正R1/R2/R3，已达到原默认局部修正上限。后续应由P按模块重新审查方法和责任分配，先查R3实际内容，再决定可复用与替换；不要继续盲目全舰循环，不自动进入精建，不修改已确认效果。已确认图中的主要体块问题必须在粗模阶段修正。

R3尚未执行：重开验证、非目标/拓扑回归、排气/姿态复测、渲染/实看、C独检、A设计对照、用户审阅、导出和Godot验证。没有正式模块导出包。

## 进程与交接状态

`logs/14_build_r3.log`是最后一个Blender命令，已正常结束并保存。旧R2渲染/检查进程也已回收完成；无仍运行的B建模/渲染进程。R3后只进行记录、文件哈希和索引维护，没有启动新的Blender操作。

最新哈希及文件齐套记录见 `data/frozen_handoff.json`。B仍可被P复用，具体模块或唯一装配任务须由P按新流程派发；此报告不自行认领下一任务。


Handoff sent through the app to P and A; tool returned success. Own run registered. Index rebuild is pending A registration of concurrent 2026-10-07_2339_planner_parallel_v07 (logs/16_index.log); A notified. Journal sync and evidence-scoped lesson recorded. This does not affect frozen model hashes.
